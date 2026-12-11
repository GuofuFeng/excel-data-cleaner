import sys
import time
import requests
import json
from datetime import datetime

# API Configuration
API_URL = "https://api168.cmzjapi.com/portal/api/upData"
PAYLOAD = {"site": "9"}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Content-Type": "application/x-www-form-urlencoded",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.cmzj11111.com",
    "Referer": "https://www.cmzj11111.com/"
}

# Ensure terminal outputs are printed properly on Windows (UTF-8 encoding)
# Force sys.stdout to output in utf-8 even when writing to pipe/file or run in terminal
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    # Fallback for Python versions older than 3.7
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# State dictionary to remember the last checked details
# Format: { id: { "name": str, "issue_name": str, "number": list, "zodiac": list } }
last_draw_state = {}

def get_current_time_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def fetch_lottery_data():
    """
    Queries the backend API server.
    """
    try:
        response = requests.post(API_URL, data=PAYLOAD, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            res_json = response.json()
            if res_json.get("code") == 1:
                return res_json.get("data", {}).get("award", [])
            else:
                print(f"[{get_current_time_str()}] API return error: {res_json.get('msg')}")
        else:
            print(f"[{get_current_time_str()}] HTTP error: status code {response.status_code}")
    except Exception as e:
        print(f"[{get_current_time_str()}] Request exception: {e}")
    return []

def format_award_details(award):
    """
    Formats the numbers and zodiacs for output.
    """
    numbers = award.get("number", [])
    zodiacs = award.get("zodiac", [])

    # Check if numbers exist and are valid (not list of zeros/empty)
    if not numbers or all(x in ("00", "0", 0, None) for x in numbers):
        return None

    formatted = []
    for i, num in enumerate(numbers):
        zod = zodiacs[i] if i < len(zodiacs) else ""
        if i == 6:  # Special number separator
            formatted.append(f"+ [{num}({zod})]")
        else:
            formatted.append(f"{num}({zod})")
    return "  ".join(formatted)

def check_for_updates():
    global last_draw_state

    awards = fetch_lottery_data()
    if not awards:
        return

    for item in awards:
        cid = item.get("id")
        name = item.get("name")
        award_info = item.get("award")

        # Determine if we have draw info
        has_draw = isinstance(award_info, dict) and len(award_info) > 0
        current_issue = award_info.get("issue_name") if has_draw else None
        current_numbers = award_info.get("number", []) if has_draw else []
        current_zodiacs = award_info.get("zodiac", []) if has_draw else []

        # Check if we have seen this lottery before
        if cid not in last_draw_state:
            # Initialization
            last_draw_state[cid] = {
                "name": name,
                "issue_name": current_issue,
                "number": current_numbers,
                "zodiac": current_zodiacs
            }
            # Print initial state
            if has_draw and current_issue:
                formatted_str = format_award_details(award_info)
                if formatted_str:
                    print(f"[{get_current_time_str()}] [已初始化] {name} | 期号: {current_issue} | 开奖号码: {formatted_str}")
                else:
                    print(f"[{get_current_time_str()}] [已初始化] {name} | 期号: {current_issue} | 等待开奖中...")
            else:
                print(f"[{get_current_time_str()}] [已初始化] {name} | 等待开奖中...")
            continue

        # Get previous state
        prev = last_draw_state[cid]
        prev_issue = prev["issue_name"]
        prev_numbers = prev["number"]

        # Detect Changes

        # Case 1: Issue name changed (New draw period started, or data refreshed)
        if current_issue != prev_issue:
            if current_issue:
                formatted_str = format_award_details(award_info)
                if formatted_str:
                    print(f"\n========================================\n"
                          f"[{get_current_time_str()}] ★【期号更替并已开奖】★\n"
                          f"彩种: {name}\n"
                          f"期号: 第 {current_issue} 期 (原期号: 第 {prev_issue} 期)\n"
                          f"开奖结果: {formatted_str}\n"
                          f"========================================")
                else:
                    print(f"\n========================================\n"
                          f"[{get_current_time_str()}] ⚡【进入新期号】⚡\n"
                          f"彩种: {name}\n"
                          f"新期号: 第 {current_issue} 期 (原期号: 第 {prev_issue} 期)\n"
                          f"状态: 等待开奖...\n"
                          f"========================================")
            else:
                print(f"[{get_current_time_str()}] {name} | 期号重置 (进入无数据状态)")

            # Update state
            last_draw_state[cid] = {
                "name": name,
                "issue_name": current_issue,
                "number": current_numbers,
                "zodiac": current_zodiacs
            }

        # Case 2: Issue name is the same, but number list updated (e.g. from empty/zero values to actual values)
        elif current_issue == prev_issue and current_issue is not None:
            # Check if numbers changed
            prev_num_str = ",".join([str(x) for x in prev_numbers])
            curr_num_str = ",".join([str(x) for x in current_numbers])

            # If the numbers transitioned from nothing/zeros to actual values
            is_prev_empty = not prev_numbers or all(x in ("00", "0", 0) for x in prev_numbers)
            is_curr_filled = current_numbers and not all(x in ("00", "0", 0) for x in current_numbers)

            if prev_num_str != curr_num_str and is_curr_filled:
                formatted_str = format_award_details(award_info)
                print(f"\n========================================\n"
                      f"[{get_current_time_str()}] ★★★【第一时间开奖啦！】★★★\n"
                      f"彩种: {name}\n"
                      f"期号: 第 {current_issue} 期\n"
                      f"开奖号码: {formatted_str}\n"
                      f"========================================")

                # Update state
                last_draw_state[cid] = {
                    "name": name,
                    "issue_name": current_issue,
                    "number": current_numbers,
                    "zodiac": current_zodiacs
                }

def main():
    print("=" * 60)
    print(f"[{get_current_time_str()}] 启动六合彩开奖实时监控...")
    print(f"正在监听数据源: {API_URL}")
    print("=" * 60)

    # Run once to initialize state
    check_for_updates()
    print(f"\n[{get_current_time_str()}] 系统初始化完毕，正在持续监控变化 (采样频率: 2秒/次)...\n" + "-"*60)

    while True:
        try:
            time.sleep(2)
            check_for_updates()
        except KeyboardInterrupt:
            print(f"\n[{get_current_time_str()}] 监控已由用户手动停止。")
            break
        except Exception as e:
            print(f"[{get_current_time_str()}] 监控循环中发生错误: {e}")
            time.sleep(5)  # Back off slightly on error

if __name__ == "__main__":
    main()
