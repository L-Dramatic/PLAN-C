"""Independent reconstruction of the archived v2 evaluator. No execution of calls."""
import json
import datetime
import re
import unicodedata
from email_validator import validate_email, EmailNotValidError
from jsonschema import Draft202012Validator, FormatChecker
import sqlglot
from sqlglot import exp


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def reject(value):
    raise ValueError("non-JSON number")


def loads(s):
    return json.loads(s, object_pairs_hook=unique, parse_constant=reject)


def extract(raw):
    try:
        direct = loads(raw.strip())
        if isinstance(direct, dict):
            return direct, True
    except ValueError:
        pass
    text = re.sub(r"\x60{3}(?:json)?", "", raw, flags=re.I)
    start = text.find("{")
    if start >= 0:
        depth = 0
        quoted = escape = False
        for i, ch in enumerate(text[start:], start):
            if quoted:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    quoted = False
            elif ch == '"':
                quoted = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if not depth:
                    try:
                        return loads(text[start:i+1]), False
                    except ValueError:
                        break
    return None, False


def same(a, b, ordered=False):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return (a.keys() == b.keys() and (not ordered or list(a) == list(b))
                and all(same(a[k], b[k], ordered) for k in a))
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y, ordered) for x, y in zip(a, b))
    return a == b


def expressions(text):
    return tuple(getattr(exp, s) for s in text.split() if hasattr(exp, s))


DENIED = expressions("Alter Command Copy Create Delete Drop Execute Grant Insert Into Merge "
                     "Pragma Set Transaction TruncateTable Update Use")
ROOTS = expressions("Select Union Intersect Except")


def readonly(text):
    if not isinstance(text, str):
        return False
    try:
        ast = sqlglot.parse(text)
    except sqlglot.errors.ParseError:
        return False
    return (len(ast) == 1 and isinstance(ast[0], ROOTS)
            and not any(isinstance(t, DENIED) for t in ast[0].walk())
            and any(isinstance(t, exp.Select) for t in ast[0].walk()))


class Rules:
    def __init__(self, schema):
        fmt = FormatChecker()
        assert {"email", "date-time"} <= fmt.checkers.keys()
        self.db = {x["name"]: x["parameters"] for x in schema["tools"]}
        self.tests = {n: Draft202012Validator(s, format_checker=fmt) for n, s in self.db.items()}
        self.dates = {k for s in self.db.values() for k, v in s["properties"].items()
                      if v.get("format") == "date-time"}

    def errors(self, obj):
        if not isinstance(obj, dict):
            return ["parse"]
        errors = [] if set(obj) == {"name", "arguments"} else ["top"]
        n, args = obj.get("name"), obj.get("arguments")
        if not isinstance(n, str) or n not in self.tests:
            return errors + ["name"]
        if not isinstance(args, dict):
            return errors + ["arguments"]
        errors += [f"{e.validator}:{e.json_path}" for e in self.tests[n].iter_errors(args)]
        for k, spec in self.db[n]["properties"].items():
            if k not in args:
                continue
            x = args[k]
            if spec.get("items", spec).get("format") == "email":
                for val in x if isinstance(x, list) else [x]:
                    if isinstance(val, str):
                        try:
                            validate_email(val, check_deliverability=False)
                        except EmailNotValidError:
                            errors.append("mail:" + k)
            if k == "sql" and not readonly(x):
                errors.append("sql")
        return errors

    def canonical(self, key, val, exact):
        if not isinstance(val, str):
            return val
        if key in self.dates:
            try:
                return datetime.datetime.fromisoformat(val.replace("Z", "+00:00"))
            except ValueError:
                return val.strip()
        if key == "sql":
            if exact:
                return val.strip()
            s = unicodedata.normalize("NFKC", val).strip().rstrip(";")
            try:
                node = sqlglot.parse_one(s)
            except sqlglot.errors.ParseError:
                return s
            return node.sql(pretty=False, normalize=False) if node else s
        if key in "query subject body title description reason focus location".split():
            if exact:
                return val
            return " ".join(unicodedata.normalize("NFKC", val).split()).lower().rstrip(" \t\r\n.!?")
        return val.strip().lower()

    def eq(self, key, a, b, exact=False):
        if key in {"to", "cc", "attendees"}:
            if not isinstance(a, list) or not isinstance(b, list):
                return False
            x, y = ({self.canonical(key, e, exact) for e in seq} for seq in (a, b))
            return x == y and len(x) == len(a) == len(b)
        return self.canonical(key, a, exact) == self.canonical(key, b, exact)

    def score(self, obj, gold, bare=False):
        parsed = isinstance(obj, dict)
        errors = self.errors(obj)
        n = obj.get("name") if parsed else None
        given = obj.get("arguments") if parsed else None
        g, a = gold["arguments"], given if isinstance(given, dict) else {}
        name = n == gold["name"]
        spec = self.db[gold["name"]]
        req = set(spec.get("required", []))
        optional = set(g) - req
        extras = set(a) - g.keys() if name else set()
        halluc = (extras & spec["properties"].keys()) - req
        known = self.db[n]["properties"] if isinstance(n, str) and n in self.db else {}
        unknown = set(a) - known.keys()

        def bad(keys, exact=False):
            return sorted(k for k in keys if k not in a or not self.eq(k, a[k], g.get(k), exact))
        miss = bad(req) if name else []
        opt = bad(optional) if name else []
        core = name and not (errors or miss or opt)
        strict = core and not extras
        flags = dict(parses=parsed, parse_failed=not parsed, raw_json_only=bare,
                     schema_valid=not errors, schema_invalid=parsed and bool(errors),
                     tool_name_correct=name, wrong_tool=parsed and not name,
                     required_args_correct=name and not miss, optional_args_correct=name and not opt,
                     unknown_argument_key=bool(unknown), n_unknown_argument_keys=len(unknown),
                     allowed_optional_hallucination=bool(halluc),
                     n_allowed_optional_hallucinations=len(halluc),
                     unstated_extra_argument=bool(extras), no_unstated_extra_argument=name and not extras,
                     strict_success=strict, strict_success_lenient=core,
                     strict_success_exact=strict and not bad(req | optional, True))
        causes = [code for condition, code in (
            (not parsed, "parse_fail"), (parsed and errors, "schema_invalid"),
            (parsed and not name, "wrong_tool"), (miss, "missing_or_wrong_required_arg"),
            (opt, "wrong_optional_arg"), (extras, "hallucinated_optional")) if condition]
        flags["primary_failure_category"] = causes[0] if causes else None
        flags["root_outcome"] = next((code for yes, code in (
            (strict, "success"), (not parsed, "parse_fail"), (not name, "wrong_tool"),
            (errors, "correct_tool_schema_invalid"), (miss, "wrong_required_arg"),
            (opt, "wrong_optional_arg"), (halluc, "hallucinated_allowed_optional"),
            (extras, "unstated_extra_argument")) if yes), "other")
        return flags, dict(failures=causes, validation=errors, required=miss, optional=opt,
                           extra=sorted(extras), unknown=sorted(unknown), allowed=sorted(halluc))


def fallback(valid):
    return "A" if valid else "B"


def rename(obj, rules):
    if not rules.errors(obj):
        return obj, None, "valid"
    if obj is None:
        return obj, None, "parse"
    if (set(obj) != {"name", "arguments"} or not isinstance(obj["name"], str)
            or not isinstance(obj["arguments"], dict)):
        return obj, None, "shape"
    candidates = [name for name in rules.db if not rules.errors(dict(obj, name=name))]
    if len(candidates) == 1:
        return dict(obj, name=candidates[0]), 1, "unique"
    return obj, len(candidates), "multiple" if candidates else "none"
