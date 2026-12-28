"""Preserve the frozen worker. Bind the serialized values field to the vs parameter."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import predict14 as p
original=p.rule
def adapted(users,values):return original(users,values)
if __name__=='__main__':
    assert sys.argv[1]=='rule'
    p.rule=adapted
    p.worker(*sys.argv[1:])
