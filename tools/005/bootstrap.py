"""Bootstrap pip only in the already isolated Python 3.12 venv."""
import sys,subprocess,os
from setup_cpu import fetch,setup
from pathlib import Path
assert __debug__ and Path(sys.prefix).resolve()==(Path.cwd()/"env").resolve() and sys.prefix!=sys.base_prefix
wheel=Path("pip-25.1.1-py3-none-any.whl")
fetch("https://files.pythonhosted.org/packages/29/a2/d40fb2460e883eca5199c62cfc2463fd261f760556ae6290f88488c362c0/"+wheel.name,
      wheel,"2913a38a2abf4ea6b64ab507bd9e967f3b53dc1ede74b01b0931e1ce548751af",1825227)
sys.path.insert(0,str(wheel.resolve()))
from pip._internal.cli.main import main
assert main(["--isolated","--disable-pip-version-check","install","--no-index","--no-cache-dir","--no-deps","--no-compile",str(wheel)])==0
setup()
