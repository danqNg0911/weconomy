"""Score completed review labels against a pinned random sample."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def wilson(correct, n, z=1.959963984540054):
    if not n:
        return None
    p = correct / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [max(0.0, center - margin), min(1.0, center + margin)]


def read_workbook_labels(path, kind):
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = workbook[kind.title()].values
        headers = next(rows)
        for values in rows:
            fields = dict(zip(headers, values))
            if not any(value is not None for value in values):
                continue
            yield {
                "task_id": str(fields.get("task_id") or "").strip(),
                "verdict": str(fields.get("verdict") or "").strip().lower(),
                "reviewer": str(fields.get("reviewer") or "").strip(),
                "complete": str(fields.get("complete") or "").strip().lower() in {"yes", "true"},
                "review_note": str(fields.get("review_note") or "").strip(),
            }
    finally:
        workbook.close()


def score(manifest_path, labels_dir, kind, workbook=None, reviewer_kind="human"):
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snapshot = manifest.get("local_snapshot")
    if snapshot:
        for folder, hashes in (
            (snapshot["path"], snapshot["file_sha256"]),
            (manifest["evidence_bundle"], manifest["source_input_sha256"]),
        ):
            for name, expected_hash in hashes.items():
                path = ROOT / folder / name
                if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
                    raise ValueError(f"Evaluation input changed: {path}")
    expected_rows = []
    for shard in manifest[kind]:
        path = manifest_path.parent / Path(shard["path"].replace("\\", "/")).name
        data = path.read_bytes()
        # Git can convert the original Windows line endings on checkout.
        lf = data.replace(b"\r\n", b"\n")
        if shard["sha256"] not in {
            hashlib.sha256(lf).hexdigest(), hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()
        }:
            raise ValueError(f"Review packet changed: {path}")
        expected_rows.extend(read_jsonl(path))
    expected = {row["task_id"] for row in expected_rows}
    if not expected or len(expected_rows) != len(expected) or expected != set(manifest["selected_task_ids"][kind]):
        raise ValueError("Review packet task IDs do not match the locked sample")
    prefix = "edge-" if kind == "edges" else "node-"
    observed, duplicates = {}, []
    labels = read_workbook_labels(workbook, kind) if workbook else (
        row for path in sorted(Path(labels_dir).rglob("*.jsonl")) for row in read_jsonl(path)
        if isinstance(row.get("task_id"), str) and row["task_id"].startswith(prefix)
    )
    for row in labels:
        task_id = row["task_id"]
        if task_id in observed:
            duplicates.append(task_id)
        observed[task_id] = row
    unknown = sorted(set(observed) - expected)
    incomplete = sorted(task_id for task_id, row in observed.items() if task_id in expected and
                        (row.get("verdict") not in {"correct", "incorrect", "uncertain"} or
                         not str(row.get("reviewer") or "").strip() or row.get("complete") is not True or
                         (row.get("verdict") != "correct" and not str(row.get("review_note") or "").strip())))
    valid = {task_id: row for task_id, row in observed.items()
             if task_id in expected and task_id not in incomplete}
    verdicts = Counter(row["verdict"] for row in valid.values())
    n = len(valid)
    is_complete = n == len(expected) and not duplicates and not unknown
    conservative_correct = verdicts["correct"]
    interval = wilson(conservative_correct, n) if is_complete else None
    result = {
        "kind": kind,
        "reviewer_kind": reviewer_kind,
        "export": manifest["export"],
        "local_snapshot": snapshot,
        "selection": manifest["selection"],
        "seed": manifest["seed"],
        "source_population_size": manifest["populations"]["edges" if kind == "edges" else "connected_nodes"],
        "sample_size": len(expected),
        "valid_labels": n,
        "sample_coverage": n / len(expected) if expected else 0.0,
        "full_sample_complete": is_complete,
        "verdicts": dict(verdicts),
        "unknown_task_ids": unknown,
        "duplicate_task_ids": sorted(set(duplicates)),
        "missing_task_count": len(expected - set(observed)),
        "incomplete_task_count": len(incomplete),
        "estimated_precision": conservative_correct / n if is_complete and reviewer_kind == "human" else None,
        "wilson_95_interval": interval,
        "interpretation": (
            "The interval covers sampling variation in AI verdicts; it does not account for AI judging errors."
            if reviewer_kind == "ai"
            else "Sample estimate; uncertain labels count as incorrect."
        ),
    }
    if reviewer_kind == "ai":
        result["ai_correct_share"] = conservative_correct / n if is_complete else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--labels-dir", type=Path)
    source.add_argument("--workbook", type=Path)
    parser.add_argument("--kind", choices=("edges", "nodes"), required=True)
    parser.add_argument("--reviewer-kind", choices=("human", "ai"), default="human")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = score(args.manifest, args.labels_dir, args.kind, workbook=args.workbook, reviewer_kind=args.reviewer_kind)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ("kind", "reviewer_kind", "sample_size", "valid_labels", "sample_coverage", "verdicts",
              "ai_correct_share" if args.reviewer_kind == "ai" else "estimated_precision", "wilson_95_interval")
    print(json.dumps({k: result[k] for k in fields}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
