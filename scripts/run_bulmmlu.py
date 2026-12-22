"""Runs BulMMLU with one model, without thinking, one question at a time."""

import argparse
import pathlib
import time

from bgbench import bulmmlu, records, server, streaming


def ask(url, config, model, question):
    options = dict(zip("ABCD", question["options"], strict=True))
    prompt = config["prompts"]["multiple_choice"].format(question=question["question"], **options)
    return streaming.complete(url, server.request_body(config, model, prompt))


def main():
    config = server.load_config()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=sorted(config["models"]))
    parser.add_argument("data", type=pathlib.Path, help="directory with the BulMMLU test CSV files")
    parser.add_argument("--models-dir", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--port", type=int, default=8082)
    arguments = parser.parse_args()

    done = {row["id"] for row in records.read(arguments.out)}
    questions = [q for q in bulmmlu.load(arguments.data) if q["id"] not in done][: arguments.limit]
    if questions:
        command = server.command(config, arguments.model, arguments.models_dir, arguments.port, vision=False)
        with server.running(command, arguments.port, arguments.out.with_suffix(".log")) as url:
            for question in questions:
                start = time.time()
                reply = ask(url, config, arguments.model, question)
                answer = bulmmlu.parse_answer(reply["content"])
                row = {"id": question["id"], "gold": question["answer"], "answer": answer}
                row |= {"correct": answer == question["answer"], "start": start, "end": time.time()}
                records.append(arguments.out, row | reply)
    rows = records.read(arguments.out)
    print(f"{sum(r['correct'] for r in rows)} of {len(rows)} correct")


if __name__ == "__main__":
    main()
