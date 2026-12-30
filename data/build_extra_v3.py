#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V3 eval extension: 30 colloquial / paraphrased / spacing-variant questions (Q-61 ~ Q-90),
all 100% synthetic and grounded in the same 100-doc synthetic corpus.

Design rules for the 30 items (style = "paraphrase_colloquial"):
  - everyday wording ("방값", "집세", "버스비", "학비", "빚", "견본" ...) instead of the document's
    official nouns, and numbers often written in Korean words ("이십만 원", "석 달", "넉 달", "일 년")
  - a few spacing-collapsed / abbreviated forms as real users type them
    ("면접보러", "자격증응시료", "얼마부터얼마까지")
  - gold_doc_id is one of the 40 documents that were NOT a gold doc in the V2 60-item set,
    so the full 90-item set has 90 distinct gold documents (1:1 with docs)
  - every item keeps an `evidence` substring that must exist verbatim in the gold document body

Outputs (written by write_eval_v3):
  eval_questions_v3.jsonl   90 items = the 60 V2 items (byte-identical, first 60 lines) + 30 new items
  dataset_stats_v3.json     distribution / subset / hash stats
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()

EXTRA_QUESTIONS = [
    # ---------------------------- 주거 (6) ----------------------------
    dict(qid="Q-61", gold="H-01", difficulty="medium",
         question="서울에서 부모님이랑 따로 자취하는 30대인데, 소득이 하위 60% 안에 들면 한 달에 이십만 원씩 열두 달 동안 방값을 보태 준대요. 진짜인가요?",
         answer="맞습니다. 서울특별시에 1년 이상 계속 거주하는 19~39세 무주택 청년 1인 가구(기준 중위소득 60% 이하, 임차보증금 5천만원·월세 60만원 이하 주택)에게 월세 최대 20만원을 12개월간 지원합니다.",
         evidence="월세 최대 20만원을 12개월간"),
    dict(qid="Q-62", gold="H-06", difficulty="hard",
         question="경기도에서 전세로 사는 20대 후반인데, 나중에 집주인한테 보증금 못 받을까 봐 드는 보험 있잖아요. 그 보험료를 좀 내준다던데 최대 얼마까지 해 줘요?",
         answer="경기도는 전세보증금반환보증 보험료를 실제 납부액 범위에서 최대 25만원까지 지원합니다(19~39세 무주택 청년, 연소득 6천만원 이하, 전세보증금 3억원 이하, 보험료 납부일부터 60일 이내 신청).",
         evidence="보험료 최대 25만원까지"),
    dict(qid="Q-63", gold="H-12", difficulty="hard",
         question="부산에 사는 30대 초반인데 전세대출 이자를 시에서 대신 내준다고요? 대출을 얼마까지 받았을 때 몇 년 동안 얼마나 보태 주나요?",
         answer="부산시는 전세자금 대출한도 1억원 이내에 대해 이자 연 2%를 최대 5년간 지원합니다(19~39세, 연소득 6천만원 이하, 전세보증금 2억 5천만원 이하).",
         evidence="이자 연 2%를 최대 5년간"),
    dict(qid="Q-64", gold="H-13", difficulty="hard",
         question="서울에서 공공이 사들인 집에 시세보다 훨씬 싸게 살 수 있다는데, 서울은 원래 가격의 몇 퍼센트 수준이고 보증금은 얼마부터얼마까지인가요?",
         answer="서울특별시는 시세의 45% 수준으로 공급합니다. 보증금 500만원~2,000만원, 월 임대료 15만원~35만원입니다(19~39세, 도시근로자 월평균소득 100% 이하).",
         evidence="시세의 45%"),
    dict(qid="Q-65", gold="H-16", difficulty="hard",
         question="인천 사는데요, 공공이 사들인 집을 시세 반값 정도로 준다던데 소득이 어느 정도면 들어갈 수 있고 월세는 얼마쯤 하나요?",
         answer="인천광역시는 시세의 50% 수준으로 공급하며, 도시근로자 월평균소득 100% 이하인 19~39세 무주택 청년이 대상입니다. 보증금 300만원~1,000만원, 월 임대료 10만원~24만원입니다.",
         evidence="시세의 50%"),
    dict(qid="Q-66", gold="H-18", difficulty="medium",
         question="경기도에 있는 대학 다니는데, 학교 근처에 아주 싼 기숙사 같은 게 있대요. 두 명이 한 방 쓰고 관리비는 따로 내야 하나요? 한 달에 얼마나 내요?",
         answer="경기 청년 공공기숙사는 2인실, 월 임대료 8만원~14만원이며 공과금은 별도입니다(19~39세, 소득 기준 없음, 최장 3년 연장 가능).",
         evidence="공과금 별도"),
    # ---------------------------- 취업·일자리 (6) ----------------------------
    dict(qid="Q-67", gold="J-03", difficulty="hard",
         question="경기도 사는 취준생인데요, 면접보러 갈 때 쓰는 버스비 같은 거 준다고 해서요. 한 번에 얼마씩, 일 년에 몇 번까지 받을 수 있나요?",
         answer="경기도는 면접 1회당 3만원, 연 최대 8회(최대 24만원)까지 지원합니다(19~39세 구직 청년, 경기도 외 다른 시·도 기업 면접 대상, 면접일로부터 14일 이내 신청).",
         evidence="연 최대 8회"),
    dict(qid="Q-68", gold="J-05", difficulty="medium",
         question="서울에서 새 직장에 붙었는데, 몇 달만 버티면 보너스처럼 돈을 준대요. 석 달째랑 반년째에 각각 얼마씩 주나요? 알바처럼 짧게 일해도 되나요?",
         answer="서울시 청년 취업성공수당은 3개월 근속 시 50만원, 6개월 근속 시 50만원(합계 100만원)을 지급합니다. 주 30시간 이상 근로자만 해당합니다(19~34세, 중위소득 100% 이하).",
         evidence="3개월 근속 시 50만원"),
    dict(qid="Q-69", gold="J-09", difficulty="medium",
         question="서울에 사는 20대 취준생인데, 회사에서 몇 달 일해 보는 인턴을 시켜 준대요. 한 달에 얼마 받고, 일주일에 몇 시간 일하나요?",
         answer="서울시 청년 일경험 인턴십은 3개월 과정, 주 40시간 근무 조건으로 월 210만원을 지급합니다(19~29세 미취업 청년, 고등학교 졸업 이상).",
         evidence="월 210만원"),
    dict(qid="Q-70", gold="J-11", difficulty="medium",
         question="부천에 사는 30대 초반인데요, 아르바이트처럼 짧게 다니는 인턴이 있다고요? 넉 달 한다던데 한 달 월급은 얼마고 일주일에 몇 시간인가요?",
         answer="부천시 청년 시간제 인턴은 4개월 과정, 주 25시간 근무 조건으로 월 150만원을 지급합니다(19~34세 미취업 청년).",
         evidence="주 25시간"),
    dict(qid="Q-71", gold="J-16", difficulty="hard",
         question="집에서 컴퓨터로만 무료 직업교육을 들을 수 있는 데가 있나요? 매달 용돈처럼 주는 돈도 있다던데 얼마고, 출석은 몇 퍼센트 넘어야 수료되나요?",
         answer="전국 온라인 청년 직무캠프는 3개월 과정의 온라인 비대면 화상강의로, 수강료 전액에 매월 25만원의 훈련수당을 지급합니다. 출석률이 85% 이상이어야 수료됩니다(19~39세).",
         evidence="출석률이 85%"),
    dict(qid="Q-72", gold="J-19", difficulty="medium",
         question="인천에서 해외 취업 준비 중인 30대인데, 토익 같은 시험 치른 돈을 돌려준대요. 한 번에 얼마까지, 일 년에 몇 번이에요?",
         answer="인천시는 어학능력시험 응시료를 1회 최대 7만원, 연 2회까지 지원합니다(19~39세, 해외취업 준비 청년, 응시일로부터 90일 이내 신청).",
         evidence="최대 7만원"),
    # ---------------------------- 교육·장학 (6) ----------------------------
    dict(qid="Q-73", gold="S-05", difficulty="medium",
         question="저소득층 대학생인데요, 학교 안 부서에서 아르바이트하면 장학금 준대요. 시급이 얼마고 일주일에 몇 시간까지 할 수 있나요?",
         answer="국가근로장학금 교내근로 유형은 시급 10,500원이며 주 20시간 이내로 소속 대학 내 부서에서 근로합니다(소득구간 8구간 이하, 직전 학기 평점 C0 이상).",
         evidence="시급 10,500원"),
    dict(qid="Q-74", gold="S-10", difficulty="medium",
         question="서울에서 대학 다니는 20대 초반인데, 시에서 학비를 일 년에 한 번 통으로 준대요. 얼마 주고, 서울에 얼마나 살아야 하나요?",
         answer="서울시는 신청일 기준 1년 이상 서울특별시에 주민등록을 둔 19~29세 재학생(휴학생 제외)에게 등록금 연 120만원을 지원합니다.",
         evidence="연 120만원"),
    dict(qid="Q-75", gold="S-11", difficulty="hard",
         question="경기도에 산 지 꽤 된 30대 대학생인데요, 학비 말고 생활비 명목으로 매년 돈을 준다고요? 경기도에 몇 년 살아야 하고 얼마 주나요?",
         answer="경기도는 신청일 기준 2년 이상 경기도에 주민등록을 둔 19~34세 대학생(재학생)에게 생활비 장학금 연 150만원을 지원합니다.",
         evidence="연 150만원"),
    dict(qid="Q-76", gold="S-13", difficulty="hard",
         question="서울 사는 대학생인데, 학교 다니느라 빌린 돈의 이자를 대신 내준대요. 매년 최대 얼마까지 해 주고, 언제까지 신청해야 하나요?",
         answer="서울시는 대출 잔액 2,000만원 이하인 19~39세 청년의 학자금대출 이자를 최대 연 80만원까지 지원합니다. 이자 납부일 다음 달 15일까지 신청해야 합니다.",
         evidence="최대 연 80만원"),
    dict(qid="Q-77", gold="S-16", difficulty="hard",
         question="광주에 사는 30대인데, 학자금 빚 이자를 시에서 대신 내준다고요? 빚이 얼마 이하여야 하고 매년 얼마까지 내 주나요?",
         answer="광주광역시는 대출 잔액 1,500만원 이하인 19~39세 청년에게 학자금대출 이자를 최대 연 40만원까지 지원합니다.",
         evidence="대출 잔액 1,500만원 이하"),
    dict(qid="Q-78", gold="S-18", difficulty="medium",
         question="부천 사는데 자격증응시료 같은 거 돌려받을 수 있대요. 한 번에 얼마까지, 일 년에 몇 번이에요?",
         answer="부천시는 자격증 응시료 실비를 1회 최대 15만원, 연 3회까지 지원합니다(19~34세, 합격·불합격 여부와 관계없이 지원).",
         evidence="최대 15만원"),
    # ---------------------------- 창업 (6) ----------------------------
    dict(qid="Q-79", gold="C-04", difficulty="medium",
         question="부산에서 가게를 새로 차리려는데, 사업 시작 자금을 시에서 최대 얼마까지 준대요? 골목 가게도 해당되나요?",
         answer="부산시는 업종 제한 없이 창업 3년 이내이거나 예비창업자인 19~39세 청년에게 사업화 비용을 최대 3,000만원까지 지원합니다.",
         evidence="최대 3,000만원"),
    dict(qid="Q-80", gold="C-05", difficulty="hard",
         question="서울에서 혼자 온라인으로 콘텐츠 만드는 일을 시작하려는데, 사업자등록 전이어도 신청된다고요? 돈이랑 사무실을 얼마나 무료로 쓸 수 있게 해 주나요?",
         answer="서울시 1인 창조기업 지원은 사업화 자금 1,000만원과 전용 사무공간 1년 무료 혜택을 드립니다. 사업자등록 없이 예비창업자로 신청할 수 있으며, 선정 후 3개월 안에 사업자등록을 마쳐야 합니다.",
         evidence="전용 사무공간 1년 무료"),
    dict(qid="Q-81", gold="C-07", difficulty="hard",
         question="인천에서 1인 회사 하려는데, 다른 동네는 사무실을 주던데 여긴 뭘 주나요? 돈은 얼마고요?",
         answer="인천시는 사업화 자금 600만원을 지원하고, 창업 보육센터 입주 우대 혜택을 드립니다(19~39세, 지식·정보 서비스·콘텐츠 분야 한정).",
         evidence="창업 보육센터 입주 우대"),
    dict(qid="Q-82", gold="C-09", difficulty="hard",
         question="서울에서 창업 교육을 들으려는데, 몇 주 동안 하고 끝난 뒤에도 몇 달이나 챙겨 주나요? 수료하면 돈도 주는지 궁금해요.",
         answer="서울시 청년 창업 아카데미는 12주 과정이며 수료 후 6개월 멘토링을 제공합니다. 수료자에게 지급하는 활동비는 없습니다(19~39세, 80% 이상 출석 시 수료).",
         evidence="수료 후 6개월 멘토링"),
    dict(qid="Q-83", gold="C-15", difficulty="hard",
         question="부천에서 새 제품 견본을 만드는 데 드는 비용을 지원받고 싶어요. 최대 얼마까지 해 주나요? 인증 받는 비용도 되나요?",
         answer="부천시는 시제품 설계·제작 비용을 최대 1,500만원까지 지원합니다. 인증 비용은 이 사업의 지원 범위에 포함되지 않습니다(19~39세, 제조·하드웨어·콘텐츠 분야).",
         evidence="최대 1,500만원"),
    dict(qid="Q-84", gold="C-20", difficulty="medium",
         question="부산에서 작은 사무실 빌려서 일하려는데, 사무실 집세를 몇 달 동안 얼마씩 보태 주나요?",
         answer="부산시는 창업 임차료를 월 25만원씩 10개월간 지원합니다(19~39세, 창업 3년 이내, 지역 내 사무실·상가 임대차계약자).",
         evidence="월 25만원씩 10개월간"),
    # ---------------------------- 생활·복지 (6) ----------------------------
    dict(qid="Q-85", gold="L-01", difficulty="easy",
         question="서울 사는 30대인데요, 영화나 전시 보러 다니라고 일 년에 한 번 포인트를 준대요. 얼마 주고 어디에 쓸 수 있나요?",
         answer="서울시는 19~39세 청년에게 문화활동비 연 20만원을 포인트로 지급하며, 공연·영화·도서·전시에 사용할 수 있습니다(지급 연도 12월 31일까지 사용).",
         evidence="연 20만원"),
    dict(qid="Q-86", gold="L-05", difficulty="medium",
         question="서울에서 지하철 타고 다니는 30대인데, 교통카드에 매달 돈을 채워 준대요. 얼마씩 주고, 몇 달에 한 번씩 신청해야 하나요?",
         answer="서울시는 19~34세 청년에게 교통비 월 5만원을 교통카드 포인트로 충전해 드리며, 분기마다 신청해야 계속 지급됩니다.",
         evidence="월 5만원"),
    dict(qid="Q-87", gold="L-07", difficulty="easy",
         question="부천에 사는 30대인데, 버스비 부담이 커서 시에서 매달 조금씩 보태 준다고요? 한 달에 얼마고, 몇 살까지 받을 수 있나요?",
         answer="부천시는 19~34세 청년에게 교통비 월 3만원을 교통카드 포인트로 충전해 드립니다.",
         evidence="월 3만원"),
    dict(qid="Q-88", gold="L-10", difficulty="medium",
         question="부천에서 정기 검진 받으러 갈 건데, 영상검사까지 싸게 해 준대요? 얼마까지 내주고 몇 살까지 대상인가요?",
         answer="부천시는 19~34세 청년에게 기본검진과 영상검사 항목의 검진비를 15만원까지 지원합니다(연 1회, 지정 검진기관에서 검진 후 청구).",
         evidence="기본검진과 영상검사"),
    dict(qid="Q-89", gold="L-13", difficulty="medium",
         question="전국 어디서나 마음이 힘들 때 상담사랑 이야기하는 걸 무료로 열 번까지 해 준다는데 맞나요? 한 번에 몇 분 정도 하나요?",
         answer="네. 전국 청년 마음건강 바우처는 전문 상담사와 대면·비대면 상담으로 10회 무료 상담을 받을 수 있으며, 1회당 50분입니다(19~39세, 소득 기준 없음).",
         evidence="10회 무료 상담"),
    dict(qid="Q-90", gold="L-18", difficulty="medium",
         question="전국 어디서나 밤낮없이 인터넷이나 화상으로 하는 무료 변호사 상담이 있대요. 몇 번까지 되고, 어떻게 접수하나요?",
         answer="전국 청년 법률구조 온라인 상담은 변호사 무료 상담을 1인 3회까지 지원하며, 온라인 서면·화상 상담으로 24시간 접수합니다(19~39세, 소득 기준 없음).",
         evidence="24시간 접수"),
]

COLLOQUIAL_STYLE = "paraphrase_colloquial"
EXPECTED_SUBSET_COUNTS = {"주거": 6, "취업·일자리": 6, "교육·장학": 6, "창업": 6, "생활·복지": 6}


def build_extra(docs):
    by_id = {d["doc_id"]: d for d in docs}
    out = []
    for q in EXTRA_QUESTIONS:
        gold = by_id[q["gold"]]
        assert q["evidence"] in gold["body"], ("evidence missing", q["qid"], q["gold"], q["evidence"])
        assert len(q["question"]) >= 25
        out.append({
            "qid": q["qid"],
            "question": q["question"],
            "gold_doc_id": q["gold"],
            "gold_title": gold["title"],
            "category": gold["category"],
            "difficulty": q["difficulty"],
            "style": COLLOQUIAL_STYLE,
            "answer": q["answer"],
            "evidence": q["evidence"],
        })
    return out


def build_eval_v3(docs, questions_v2, outdir=HERE):
    extra = build_extra(docs)
    assert len(extra) == 30, len(extra)
    allq = list(questions_v2) + extra
    # ---- sanity checks ----
    assert len(allq) == 90, len(allq)
    assert len({q["qid"] for q in allq}) == 90
    golds = [q["gold_doc_id"] for q in allq]
    assert len(golds) == len(set(golds)) == 90, "all 90 gold docs must be distinct"
    sub_counts = {c: sum(1 for q in extra if q["category"] == c) for c in EXPECTED_SUBSET_COUNTS}
    assert sub_counts == EXPECTED_SUBSET_COUNTS, sub_counts
    by_id = {d["doc_id"]: d for d in docs}
    for q in extra:
        assert q["evidence"] in by_id[q["gold_doc_id"]]["body"]
        assert q["gold_doc_id"] not in {x["gold_doc_id"] for x in questions_v2}
    return allq, extra


def write_eval_v3(docs, questions_v2, outdir=HERE):
    allq, extra = build_eval_v3(docs, questions_v2, outdir)
    os.makedirs(outdir, exist_ok=True)
    # first 60 lines: byte-identical copy of the V2 file; then the 30 new lines
    with open(os.path.join(outdir, "eval_questions_v2.jsonl"), "r", encoding="utf-8") as f:
        v2_lines = [ln for ln in f.read().splitlines() if ln.strip()]
    assert len(v2_lines) == 60
    with open(os.path.join(outdir, "eval_questions_v3.jsonl"), "w", encoding="utf-8") as f:
        for ln in v2_lines:
            f.write(ln + "\n")
        for q in extra:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")

    def count(seq, field):
        out = {}
        for q in seq:
            out[q[field]] = out.get(q[field], 0) + 1
        return dict(sorted(out.items()))

    stats = {
        "n_docs": len(docs),
        "n_questions": len(allq),
        "n_questions_existing60": len(questions_v2),
        "n_questions_colloquial30": len(extra),
        "seed": 20261230,
        "synthetic": True,
        "subsets": {
            "existing60": {"n": len(questions_v2), "style": count(questions_v2, "style"),
                           "difficulty": count(questions_v2, "difficulty"),
                           "categories": count(questions_v2, "category")},
            "colloquial30": {"n": len(extra), "style": count(extra, "style"),
                             "difficulty": count(extra, "difficulty"),
                             "categories": count(extra, "category")},
        },
        "style_all90": count(allq, "style"),
        "difficulty_all90": count(allq, "difficulty"),
        "categories_all90": count(allq, "category"),
        "gold_docs_distinct": len({q["gold_doc_id"] for q in allq}),
        "gold_docs_cover_all_corpus": len({q["gold_doc_id"] for q in allq}) == len(docs),
        "evidence_assert_all_in_gold_body": True,
        "avg_question_chars": {
            "existing60": round(sum(len(q["question"]) for q in questions_v2) / len(questions_v2), 1),
            "colloquial30": round(sum(len(q["question"]) for q in extra) / len(extra), 1),
        },
    }
    with open(os.path.join(outdir, "eval_questions_v3.jsonl"), "rb") as f:
        stats["sha256_eval_questions_v3"] = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.join(outdir, "eval_questions_v2.jsonl"), "rb") as f:
        stats["sha256_existing60"] = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.join(outdir, "dataset_stats_v3.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    return stats


if __name__ == "__main__":
    # local convenience: needs data/eval_questions_v2.jsonl (backup copy of the V2 60-item file)
    with open(os.path.join(HERE, "corpus.jsonl"), encoding="utf-8") as f:
        docs = [json.loads(l) for l in f if l.strip()]
    if not os.path.exists(os.path.join(HERE, "eval_questions_v2.jsonl")):
        import shutil
        shutil.copyfile(os.path.join(HERE, "eval_questions.jsonl"), os.path.join(HERE, "eval_questions_v2.jsonl"))
    with open(os.path.join(HERE, "eval_questions_v2.jsonl"), encoding="utf-8") as f:
        q2 = [json.loads(l) for l in f if l.strip()]
    st = write_eval_v3(docs, q2, HERE)
    print(json.dumps(st, ensure_ascii=False, indent=2))
