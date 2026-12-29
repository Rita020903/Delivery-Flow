"""A reproducible fictional workload. No external downloads or assets."""
from datetime import datetime, timedelta
import random
from .samples import scenarios
from .domain import new_case, change

# Each population represents a different point in the delivery cycle.
DISTRIBUTIONS = [
    [4,4,2,5,4,5,6,3,2,7,8,22,24],
    [10,7,3,6,5,6,7,4,3,8,9,18,10],
    [18,11,6,8,7,6,6,3,1,7,6,11,6],
]
ORDER = ["plan","clip","retake","write","translate","review","fix","retry",
         "appeal","ready","sent","accepted","paid"]


def generate(now):
    rng=random.Random(1701)
    designs=scenarios()
    assert len(designs)==48
    for batch, counts in enumerate(DISTRIBUTIONS,1):
        states=[s for s,count in zip(ORDER,counts) for _ in range(count)]
        assert len(states)==96
        rng.shuffle(states)
        if batch==1:
            for offset,state in enumerate(("fix","plan","clip","appeal","review","ready","sent","accepted","retry","retake")):
                pos=states.index(state,offset)
                states[offset],states[pos]=states[pos],states[offset]
        for j,target in enumerate(states):
            seq=(batch-1)*96+j+1
            spec=designs[j//2]
            supplier=(j+j//2+batch+1)%2
            values={k:spec[k] for k in ("scene","room","task","variant","instruction")}
            values.update(id=f"DF-{seq:04d}",batch=f"B-{batch:02d}",
                          due=(now.date()+timedelta(days=(2,6,12)[batch-1])).isoformat(),
                          vendor=["青柚工坊","松石小组"][supplier],cents=[1250,1400][supplier],
                          example=spec)
            case=new_case(values)
            steps=["capture","check","annotate","translate"]
            at={"plan":0,"clip":1,"write":2,"translate":3,"review":4}
            if target in at:
                steps=steps[:at[target]]
            elif target=="retake":
                steps=["capture","reshoot"]
            elif target in ("fix","retry","appeal"):
                steps+=["fail"]+{"fix":[],"retry":["correct"],"appeal":["appeal"]}[target]
            else:
                if seq%6==0:
                    steps+=["fail","correct"]
                steps+=["pass"]+["deliver","accept","settle"][:ORDER.index(target)-ORDER.index("ready")]
            bad="fail" in steps or (target=="review" and seq%2==1)
            correct=[pair[1] for pair in spec["steps"]]
            draft=correct.copy()
            if bad:
                draft[1]=spec["wrong"]
            payload={
                "capture":{"clip":f"SIM-{seq:04d}"},
                "reshoot":{"note":"关键动作被遮挡，请换一个机位重新拍摄。"},
                "check":{"instruction":spec["instruction"]},
                "annotate":{"zh":[pair[0] for pair in spec["steps"]]},
                "translate":{"en":draft},
                "fail":{"category":spec["category"],"errors":[2],"note":spec["reason"]},
                "correct":{"en":correct.copy(),"note":"对照中文步骤逐行修订。"},
                "appeal":{"note":"请对照第二个动作的观察视角，重新确认适用的规则。"},
            }
            end=now-timedelta(hours=rng.randint(1,155),minutes=rng.randint(0,59))
            gap=timedelta(hours=rng.randint(3,15))
            start=end-len(steps)*gap
            yield case,"create","模拟任务建档",start
            for step,a in enumerate(steps,1):
                note=change(case,a,payload.get(a,{}))
                if a=="settle":
                    case["receipt"]=f"INIT-{batch}-{supplier+1}"
                yield case,a,note,start+step*gap
