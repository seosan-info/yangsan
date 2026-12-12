#!/usr/bin/env python3
"""양산시 시내버스 노선·정류장(routes.json)을 TAGO(38100)에서 만든다.

- 노선 목록: BusRouteInfoInqireService/getRouteNoList (cityCode=38100)
- 노선별 정류장: BusRouteInfoInqireService/getRouteAcctoThrghSttnList (routeId)
- 요청은 사이트가 쓰는 TAGO 프록시(seosan-bus.aitalk-private.workers.dev)를 통해 보낸다.
사용:  python3 tools/build_routes_json.py [--limit N]
"""
import json, sys, time, urllib.parse, urllib.request

API = "https://seosan-bus.aitalk-private.workers.dev/"
CITY = "38100"
UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36"


def call(path, **params):
    q = urllib.parse.urlencode({"path": path, **params})
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(API + "?" + q)
            req.add_header("User-Agent", UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode("utf-8"))
                code = (((j.get("response") or {}).get("header") or {}).get("resultCode"))
                if code and code != "00":
                    raise RuntimeError(f"TAGO resultCode {code}")
                return j
        except Exception as e:            # 일시 오류는 조금 쉬고 다시
            last = e
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"{path} {params} failed: {last}")


def items(j):
    it = (((j or {}).get("response") or {}).get("body") or {}).get("items") or {}
    it = it.get("item")
    if isinstance(it, dict):
        return [it]
    return it or []


def main():
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    routes = items(call("BusRouteInfoInqireService/getRouteNoList", cityCode=CITY,
                        numOfRows=1000, pageNo=1))
    print(f"노선 {len(routes)}개", flush=True)

    out = []
    for i, r in enumerate(routes, 1):
        if limit and i > limit:
            break
        rid = r.get("routeid")
        no = str(r.get("routeno") or "").strip()
        if not rid or not no:
            continue
        j = call("BusRouteInfoInqireService/getRouteAcctoThrghSttnList",
                 cityCode=CITY, routeId=rid, numOfRows=500, pageNo=1)
        stops = []
        for s in sorted(items(j), key=lambda x: int(x.get("nodeord") or 0)):
            nm = (s.get("nodenm") or "").strip()
            if not nm:
                continue
            try:
                lat = float(s.get("gpslati"))
                lon = float(s.get("gpslong"))
            except (TypeError, ValueError):
                lat = lon = None
            stops.append([nm, s.get("nodeid") or "", lat, lon])
        out.append({
            "no": no,
            "type": r.get("routetp") or "시내버스",
            "k": "https://map.kakao.com/?q=" + urllib.parse.quote(f"{no}번버스 양산"),
            "cs": [{
                "f": (r.get("startnodenm") or "").strip(),
                "t": (r.get("endnodenm") or "").strip(),
                "stops": stops,
            }],
        })
        print(f"  [{i}/{len(routes)}] {no} · 정류장 {len(stops)}", flush=True)
        time.sleep(0.35)

    def num(no):
        import re
        d = re.sub(r"\D", "", no)
        return (int(d) if d else 99999, no)

    out.sort(key=lambda x: num(x["no"]))
    doc = {
        "updated": time.strftime("%Y-%m-%d"),
        "source": "TAGO 국가대중교통정보센터 양산시(38100) 경유정류소 · 카카오맵 버스노선",
        "routes": out,
    }
    total = sum(len(c["stops"]) for r in out for c in r["cs"])
    with open("routes.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print(f"완료: 노선 {len(out)}개 · 정류장 {total}곳 → routes.json")


if __name__ == "__main__":
    main()
