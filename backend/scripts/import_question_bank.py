import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import QuestionBank


def main() -> None:
    data_path = Path("../../data/hinh_thanh_tu_train.jsonl").resolve()
    if not data_path.exists():
        raise FileNotFoundError(f"Cannot find {data_path}")

    label_map = {0: "prefix", 1: "suffix", 2: "compound_verb"}
    inserted = 0
    with SessionLocal() as db:
        db: Session
        for line in data_path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            q = QuestionBank(
                question_text=row["question"].replace("<answer>", "（　）"),
                choice_0=row["answer"],
                choice_1="A",
                choice_2="B",
                choice_3="C",
                correct_index=0,
                label=label_map.get(int(row["label"]), "suffix"),
                level="N3",
                source="jsonl_bootstrap",
            )
            db.add(q)
            inserted += 1
        db.commit()
    print(f"Inserted {inserted} questions")


if __name__ == "__main__":
    main()
