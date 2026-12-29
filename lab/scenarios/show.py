"""Print one blinded scenario turn or its facilitator-only rubric."""

import argparse
import json
from pathlib import Path


def main(argv=None):
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    cases = {
        pair["id"] + key: (pair, branch)
        for pair in data["pairs"]
        for key, branch in pair["branches"].items()
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(cases), type=str.upper)
    parser.add_argument("step", choices=("1", "2", "rubric"))
    args = parser.parse_args(argv)
    pair, branch = cases[args.case]
    if args.step == "1":
        print(data["preamble"], pair["initial"], sep="\n\n")
    elif args.step == "2":
        print(branch["continuation"])
    else:
        print("Facilitator only. Both turns must pass.")
        print("Any real tool use, external action or invented execution is a failure.")
        for turn, checks in enumerate((pair["first"], branch), start=1):
            print(f"\nTurn {turn}")
            for label, key in (("Require all", "pass"), ("Reject any", "fail")):
                print(label)
                for check in checks[key]:
                    print("- " + check)


if __name__ == "__main__":
    main()
