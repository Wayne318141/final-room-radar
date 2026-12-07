"""Read-only post-deployment checks for RoomRadar Cloudflare Pages."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request


def request(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "RoomRadar-SmokeTest/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def main() -> int:
    if len(sys.argv) != 2:
        print("用法：python smoke_test.py https://你的專案.pages.dev")
        return 2
    base = sys.argv[1].rstrip("/")
    checks: list[tuple[str, bool, str]] = []

    checks.append(("網址使用 HTTPS", base.startswith("https://"), ""))

    status, body = request(f"{base}/")
    checks.append(("首頁可開啟", status == 200, f"HTTP {status}"))

    status, body = request(f"{base}/api/health")
    try:
        health = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        health = {}
    checks.append(("健康檢查與 D1", status == 200 and health.get("ok") is True and health.get("database") == "D1", f"HTTP {status}"))
    checks.append(("通知資料表已套用", health.get("notifications") == "ready", f"目前狀態：{health.get('notifications', '無資料')}"))
    checks.append(("回報部署版本", bool(health.get("version")), f"版本：{health.get('version', '無')}"))
    checks.append(("回報部署 commit", bool(health.get("commit")), f"commit：{str(health.get('commit') or '無')[:8]}"))

    status, body = request(f"{base}/api/listings")
    try:
        listings = json.loads(body)
        listing_ok = status == 200 and isinstance(listings.get("items"), list) and listings.get("total") == len(listings["items"])
        detail = f"HTTP {status}，{listings.get('total', 0)} 筆房源"
    except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
        listing_ok, detail = False, f"HTTP {status}，回應格式錯誤"
    checks.append(("房源列表可讀取", listing_ok, detail))

    status, _ = request(f"{base}/admin.html")
    checks.append(("管理頁面可開啟", status == 200, f"HTTP {status}"))

    status, _ = request(f"{base}/api/admin/overview")
    checks.append(("管理 API 擋住未授權讀取", status == 401, f"HTTP {status}"))

    for label, passed, detail in checks:
        print(f"{'通過' if passed else '未通過'}｜{label}" + (f"（{detail}）" if detail else ""))
    passed_count = sum(passed for _, passed, _ in checks)
    print(f"結果：{passed_count}/{len(checks)} 通過")
    return 0 if passed_count == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
