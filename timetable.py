import re
import datetime
from flask import Blueprint, render_template, request, jsonify, session
from login import get_session, save_session
from scrape import query_data

timetable_bp = Blueprint('timetable', __name__)

# 星期映射表
WEEK_MAP = {
    '星期一': 1, '星期二': 2, '星期三': 3, '星期四': 4,
    '星期五': 5, '星期六': 6, '星期日': 7,
    '周一': 1, '周二': 2, '周三': 3, '周四': 4,
    '周五': 5, '周六': 6, '周日': 7
}

def parse_week_range(week_str):
    """
    解析周次字符串，返回包含所有上课周次的列表。
    支持格式：
    - "1-16周" -> [1, 2, ..., 16]
    - "1-4,6-15周" -> [1,2,3,4, 6,7...15]
    - "3-17周(单)" -> [3, 5, 7, ..., 17]
    - "4-18周(双)" -> [4, 6, 8, ..., 18]
    """
    if not week_str:
        return []
    
    week_str = week_str.replace('周', '').replace(' ', '')
    is_odd = '(单)' in week_str or '单周' in week_str
    is_even = '(双)' in week_str or '双周' in week_str
    
    # 去掉修饰词，只保留数字和分隔符
    clean_str = re.sub(r'[\(\)（）单双]', '', week_str)
    
    active_weeks = set()
    parts = clean_str.split(',') # 处理逗号分隔的不连续区间
    
    for part in parts:
        if '-' in part:
            try:
                start, end = map(int, part.split('-'))
                for w in range(start, end + 1):
                    active_weeks.add(w)
            except:
                pass
        else:
            try:
                active_weeks.add(int(part))
            except:
                pass
                
    # 处理单双周筛选
    result = sorted(list(active_weeks))
    if is_odd:
        result = [w for w in result if w % 2 != 0]
    if is_even:
        result = [w for w in result if w % 2 == 0]
        
    return result

def parse_course_info(raw_text):
    # --- 【新增调试代码 START】 ---
    # 将原始文本追加写入到 debug_raw_text.txt 文件中
    # if raw_text and raw_text.strip():
    #     with open('debug_raw_text.txt', 'a', encoding='utf-8') as f:
    #         f.write(f"========== NEW ITEM ==========\n")
    #         f.write(f"RAW_TEXT: {repr(raw_text)}\n") # 使用 repr() 可以看到隐藏字符比如 \n, \t
    #         f.write(f"NORMAL: {raw_text}\n\n")
    # --- 【新增调试代码 END】 ---
    if not raw_text:
        return []

    # 1. 预处理：清洗多余字符，确保只有空格作为分隔符
    # 这一步能兼容爬虫那边把 <br> 替换成的 \n 或其他符号
    clean_text = raw_text.replace('\n', ' ').replace(';', ' ').replace('；', ' ')
    
    # 2. 定义正则：不再需要复杂的 Lookahead，依靠空格(\s)自然分割
    # 逻辑：周次 + 星期 + 节次 + (中间是非贪婪的地点) + (遇到下一个周次或结尾停止)
    pattern = re.compile(
        r'((?:\d+(?:[-、,]\d+)*[^周\s]*周(?:[\(（].*?[\)）])?)+)\s*' # Group 1: 周次
        r'(星期[一二三四五六日]|周[一二三四五六日])\s*'           # Group 2: 星期
        r'(?:上午|下午|晚上)?\s*'                                # 可选时段
        r'(\d+(?:[-、,]\d+)*)节\s*'                              # Group 3: 节次
        r'(.+?)'                                                # Group 4: 地点
        # 核心：因为现在有空格了，所以 \s+ 能够精准判断下一段的开始
        r'(?=\s+\d+(?:[-、,]\d+)*[^周\s]*周|$)'
    )

    parsed_items = []
    
    # finditer 会自动处理循环匹配
    for match in pattern.finditer(clean_text):
        weeks_str = match.group(1)
        day_str = match.group(2)
        sections_str = match.group(3)
        location_str = match.group(4).strip()

        day_idx = WEEK_MAP.get(day_str, 0)
        active_weeks_list = parse_week_range(weeks_str)

        sec_parts = re.findall(r'\d+', sections_str)
        if sec_parts:
            sections = [int(s) for s in sec_parts]
            start_node = min(sections)
            end_node = max(sections)
            
            parsed_items.append({
                'day': day_idx,
                'start': start_node,
                'end': end_node,
                'span': end_node - start_node + 1,
                'location': location_str,
                'weeks_str': weeks_str,
                'active_weeks': active_weeks_list
            })

    return [item for item in parsed_items if item['day'] != 0]

@timetable_bp.route('/timetable')
def view_timetable():
    if 'cookies' not in session:
        return '<script>alert("请先登录");window.location.href="/";</script>'
    return render_template('timetable.html')

@timetable_bp.route('/api/timetable_data', methods=['POST'])
def get_timetable_json():
    if 'cookies' not in session or not session['cookies']:
        return jsonify({"error": "未登录"})
    
    s = get_session()
    req_data = request.json or {}
    year = req_data.get('year', '')
    term = req_data.get('term', '')

    try:
        # 使用 scrape.py 获取原始数据
        raw_result = query_data(s, 'schedule', year, term)
        save_session(s)

        if "error" in raw_result:
            return jsonify(raw_result)

        events = []
        headers = raw_result.get('headers', [])
        rows = raw_result.get('data', [])

        # 寻找列索引
        name_col = next((h for h in headers if '课程名称' in h), None)
        teacher_col = next((h for h in headers if '教师' in h), None)
        time_place_col = next((h for h in headers if '时间' in h and '地点' in h), None)
        time_col = next((h for h in headers if '时间' in h and '地点' not in h), None)
        place_col = next((h for h in headers if '地点' in h and '时间' not in h), None)

        for row in rows:
            course_name = row.get(name_col, '未知课程')
            teacher = row.get(teacher_col, '')
            
            raw_tp = ""
            if time_place_col:
                raw_tp = row.get(time_place_col, "")
            elif time_col and place_col:
                t_val = row.get(time_col, "")
                p_val = row.get(place_col, "")
                raw_tp = f"{t_val} {p_val}"
            else:
                for k, v in row.items():
                    if '周' in v and '节' in v:
                        raw_tp += v + " ; "

            parsed_list = parse_course_info(raw_tp)
            
            for p in parsed_list:
                events.append({
                    'name': course_name,
                    'teacher': teacher,
                    'day': p['day'],
                    'start': p['start'],
                    'end': p['end'],
                    'span': p['span'],
                    'location': p['location'],
                    'weeks_str': p['weeks_str'],
                    'active_weeks': p['active_weeks']
                })

        return jsonify({"success": True, "events": events})

    except Exception as e:
        return jsonify({"error": str(e)})