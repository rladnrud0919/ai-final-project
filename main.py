# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py
    python3 main.py 배달주문
"""
import csv
import sys
from pathlib import Path

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(Path(__file__).resolve().parent / 경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    이미_확인한_기록 = set()
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0, "중복임": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        기록 = (행[설정["날짜열"]], 분류, 값)
        if 기록 not in 이미_확인한_기록:
            이미_확인한_기록.add(기록)
            남김.append(기록)
        else:
            버림["중복임"] += 1

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print(제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍고 결과를 돌려준다."""
    단위 = 설정["단위"]
    결과 = 묶기(남김)

    합계표 = {}
    건수표 = {}
    최대표 = {}
    for 분류 in 결과:
        합계표[분류] = 결과[분류][0]
        건수표[분류] = 결과[분류][1]
        최대표[분류] = 결과[분류][2]

    표_찍기("[분류별 합계]", 합계표, 단위)
    표_찍기("[분류별 건수]", 건수표, "건")
    표_찍기("[분류별 최댓값]", 최대표, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    return 결과, 합계표


def 찾기(결과, 검색어, 단위):
    """분류 이름으로 검색해 해당 분류의 요약만 출력한다."""
    print()
    if 검색어 in 결과:
        합계, 건수, 최댓값 = 결과[검색어]
        print("[검색 결과: %s]" % 검색어)
        print("  합계   : %s %s" % (format(합계, ","), 단위))
        print("  건수   : %s 건" % format(건수, ","))
        print("  최댓값 : %s %s" % (format(최댓값, ","), 단위))
    else:
        print("'%s' 분류를 찾을 수 없습니다." % 검색어)


def 내보내기(합계표, 경로="결과.csv"):
    """분류별 합계를 새 CSV 파일로 저장한다."""
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰기 = csv.writer(f)
        쓰기.writerow(["분류", "합계"])
        for 분류, 값 in sorted(합계표.items(), key=lambda x: -x[1]):
            쓰기.writerow([분류, 값])
    print()
    print("결과를 '%s' 파일로 저장했습니다." % 경로)


def main():
    if len(sys.argv) >= 2:
        도메인명 = sys.argv[1]
        설정 = config.DOMAINS[도메인명]
    else:
        설정 = config.설정()

    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    결과, 합계표 = 분석하고_출력하기(남김, 설정)

    # ④ 결과 내보내기 (CSV)
    내보내기(합계표, "결과.csv")

    # ③ 찾기 기능
    검색어 = input("\n찾을 분류를 입력하세요 (건너뛰려면 Enter): ").strip()
    if 검색어:
        찾기(결과, 검색어, 설정["단위"])


if __name__ == "__main__":
    main()

