"""Export one step's uncached text calls as a token-only request sample."""

import argparse
import json


def step_requests(lines, step):
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        row = json.loads(line)
        # profile_node also logs the wall-clock time of the node itself.
        if row.get("step") != step or row["model"] == "__node__":
            continue
        prompt = row["prompt_tokens"]
        completion = row["completion_tokens"]
        if not all(type(n) is int and n >= 0 for n in (prompt, completion)) or (
            prompt == completion == 0
        ):
            raise ValueError(f"Missing or invalid token counts on line {number}.")
        # cost_usd is an estimate. Tags can contain application data.
        yield {"model": row["model"], "input": prompt, "output": completion}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log")
    parser.add_argument("step")
    args = parser.parse_args()
    try:
        with open(args.log, encoding="utf-8") as source:
            requests = list(step_requests(source, args.step))
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    if not requests:
        parser.error("No model calls found for this step.")
    print(json.dumps({"requests": requests}))
