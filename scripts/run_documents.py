"""Transcribes a set of page images with one model and scores every page.

The page set is a JSON list. Every page has "id", "kind" and "image" (relative to the JSON file), and either
"text" and "numbers" (scoring: synthetic, converted) or "fields" (scoring: fields).
"""

import argparse
import base64
import json
import pathlib
import time

from bgbench import records, scoring, server, streaming

PNG_SIGNATURE = b"\x89PNG"


def image_url(path):
    data = path.read_bytes()
    media_type = "png" if data.startswith(PNG_SIGNATURE) else "jpeg"
    return f"data:image/{media_type};base64,{base64.b64encode(data).decode()}"


def transcribe(url, config, model, image):
    content = [
        {"type": "image_url", "image_url": {"url": image_url(image)}},
        {"type": "text", "text": config["prompts"]["transcribe"]},
    ]
    limits = config["loop_stop"]
    detector = streaming.LoopDetector(limits["blank_characters"], limits["same_character"])
    return streaming.complete(url, server.request_body(config, model, content), detector)


def parse_arguments(config):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", choices=sorted(config["models"]))
    parser.add_argument("pages", type=pathlib.Path, help="JSON file that describes the pages")
    parser.add_argument("--scoring", choices=sorted(scoring.SCORERS), required=True)
    parser.add_argument("--models-dir", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True, help="JSONL file; existing pages are skipped")
    parser.add_argument("--limit", type=int, help="run at most this many pages")
    parser.add_argument("--port", type=int, default=8082)
    return parser.parse_args()


def main():
    config = server.load_config()
    arguments = parse_arguments(config)
    done = {row["id"] for row in records.read(arguments.out)}
    pages = [p for p in json.loads(arguments.pages.read_text(encoding="utf-8")) if p["id"] not in done]
    pages = pages[: arguments.limit]
    if not pages:
        print("nothing to do")
        return
    command = server.command(config, arguments.model, arguments.models_dir, arguments.port, vision=True)
    with server.running(command, arguments.port, arguments.out.with_suffix(".log")) as url:
        for page in pages:
            start = time.time()
            reply = transcribe(url, config, arguments.model, arguments.pages.parent / page["image"])
            row = {"id": page["id"], "kind": page["kind"], "model": arguments.model}
            row |= scoring.SCORERS[arguments.scoring](page, reply["content"])
            records.append(arguments.out, row | reply | {"start": start, "end": time.time()})
            print(page["id"], reply["finish"], f"{time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
