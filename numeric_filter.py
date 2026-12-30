#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prototype: rule-based numeric eligibility filter (regex + document metadata numbers).

Why: a cross-encoder reranker scores query-document relevance; it does not do
inequality reasoning ("2,500 < 3,000"). For queries that state a numeric eligibility
condition (age, residence period, loan balance, deposit, income bracket), a cheap
regex filter can hard-prune candidate documents whose stated threshold the user
cannot satisfy, BEFORE the cross-encoder re-ranks the survivors.

The filter only drops a candidate when BOTH sides express the same numeric concept
and the document's threshold is violated; documents without that concept are kept.
If a filter would empty the candidate list, it falls back to the unfiltered list.

Used inside the V3 Kaggle notebook (identical code embedded) and locally for tests.
"""
import re

AMOUNT_UNITS = {"억": 100_000_000, "천만": 10_000_000, "백만": 1_000_000, "만": 10_000}
_AMT = r"(?:\d[\d,]*(?:\.\d+)?\s*(?:억|천만|백만|만)\s*(?:원)?\s*){1,2}"

_AGE_RANGE_RE = re.compile(r"(\d{1,2})\s*[~\-]\s*(\d{1,2})\s*세")
_AGE_RE = re.compile(r"(?<![\d~])(\d{1,2})\s*(?:살|세)(?!\s*[~\-])")
_RESIDENCE_RE = re.compile(r"(\d+)\s*(개월|년)\s*(?:넘게|이상|째|동안)")
_LOAN_RE = re.compile(r"잔액[^\d]{0,8}(" + _AMT + r")")
_DEPOSIT_RE = re.compile(r"(?:전세)?보증금[^\d]{0,8}(" + _AMT + r")")
_INCOME_RE = re.compile(r"중위\s*(?:소득)?\s*(\d{1,3})\s*%")

_DOC_AGE_RANGE_RE = re.compile(r"(\d{1,2})\s*~\s*(\d{1,2})\s*세")
_DOC_RESIDENCE_RE = re.compile(r"(\d+)\s*(년|개월)\s*이상(?:\s*계속)?\s*(?:거주|주민등록)")
_DOC_LOAN_RE = re.compile(r"대출\s*잔액\s*(" + _AMT + r")이하")
_DOC_DEPOSIT_RE = re.compile(r"(?:전세|임차)보증금\s*(" + _AMT + r")이하")
_DOC_INCOME_RE = re.compile(r"(?:기준\s*)?중위\s*소득\s*(\d{1,3})\s*%\s*이하|도시근로자\s*월평균소득\s*(\d{1,3})\s*%\s*이하")


def parse_korean_won(text):
    """'2억 4천만 원' -> 240000000, '2,500만 원' -> 25000000, '3억원' -> 300000000."""
    m = re.search(r"(" + _AMT + r")", text)
    if not m:
        return None
    total = 0.0
    for num, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(억|천만|백만|만)", m.group(1)):
        total += float(num.replace(",", "")) * AMOUNT_UNITS[unit]
    return int(round(total)) if total > 0 else None


def extract_query_constraints(qtext):
    """Return numeric eligibility conditions stated by the user's question (empty dict if none)."""
    c = {}
    t = _AGE_RANGE_RE.sub(" ", qtext)  # ignore ranges like "19~39세" quoted from a program
    m = _AGE_RE.search(t)
    if m:
        c["age"] = int(m.group(1))
    m = _RESIDENCE_RE.search(qtext)
    if m:
        c["residence_months"] = int(m.group(1)) * (12 if m.group(2) == "년" else 1)
    m = _LOAN_RE.search(qtext)
    if m:
        v = parse_korean_won(m.group(1))
        if v:
            c["loan_balance_won"] = v
    m = _DEPOSIT_RE.search(qtext)
    if m:
        v = parse_korean_won(m.group(1))
        if v:
            c["deposit_won"] = v
    m = _INCOME_RE.search(qtext)
    if m:
        c["income_pct"] = int(m.group(1))
    return c


def extract_doc_constraints(body):
    """Pull numeric thresholds out of a (synthetic) policy document body."""
    d = {}
    m = _DOC_AGE_RANGE_RE.search(body)
    if m:
        d["age_range"] = (int(m.group(1)), int(m.group(2)))
    m = _DOC_RESIDENCE_RE.search(body)
    if m:
        d["residence_months"] = int(m.group(1)) * (12 if m.group(2) == "년" else 1)
    m = _DOC_LOAN_RE.search(body)
    if m:
        d["loan_balance_max_won"] = parse_korean_won(m.group(1))
    m = _DOC_DEPOSIT_RE.search(body)
    if m:
        d["deposit_max_won"] = parse_korean_won(m.group(1))
    m = _DOC_INCOME_RE.search(body)
    if m:
        d["income_max_pct"] = int(m.group(1) or m.group(2))
    return d


def filter_candidates(query, candidate_ids, id2doc):
    """Drop candidates whose numeric eligibility threshold the user cannot meet.

    Returns (kept, dropped, query_constraints, reasons) where reasons maps doc_id -> reason.
    Unknown concepts on the document side never cause a drop. Empty-pool fallback: keep all.
    """
    cq = extract_query_constraints(query)
    if not cq:
        return list(candidate_ids), [], cq, {}
    kept, dropped, reasons = [], [], {}
    for cid in candidate_ids:
        cd = extract_doc_constraints(id2doc[cid]["body"])
        reason = None
        if "age" in cq and "age_range" in cd:
            lo, hi = cd["age_range"]
            if not (lo <= cq["age"] <= hi):
                reason = "age %d not in %d~%d" % (cq["age"], lo, hi)
        if reason is None and "residence_months" in cq and "residence_months" in cd:
            if cq["residence_months"] < cd["residence_months"]:
                reason = "residence %dm < required %dm" % (cq["residence_months"], cd["residence_months"])
        if reason is None and "loan_balance_won" in cq and cd.get("loan_balance_max_won"):
            if cq["loan_balance_won"] > cd["loan_balance_max_won"]:
                reason = "loan_balance %d > max %d" % (cq["loan_balance_won"], cd["loan_balance_max_won"])
        if reason is None and "deposit_won" in cq and cd.get("deposit_max_won"):
            if cq["deposit_won"] > cd["deposit_max_won"]:
                reason = "deposit %d > max %d" % (cq["deposit_won"], cd["deposit_max_won"])
        if reason is None and "income_pct" in cq and cd.get("income_max_pct"):
            if cq["income_pct"] > cd["income_max_pct"]:
                reason = "income %d%% > max %d%%" % (cq["income_pct"], cd["income_max_pct"])
        if reason is None:
            kept.append(cid)
        else:
            dropped.append(cid)
            reasons[cid] = reason
    if not kept:  # safety: never hand an empty pool to the reranker
        return list(candidate_ids), [], cq, {}
    return kept, dropped, cq, reasons
