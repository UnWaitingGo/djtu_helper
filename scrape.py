import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, Any

# 依赖登录模块中的基础配置和通用头
from login import BASE_URL, HEADERS


# ==================== 数据访问 URL（爬取相关） ====================
DATA_URLS = {
    'schedule': f"{BASE_URL}/academic/student/currcourse/currcourse.jsdo",
    'score': f"{BASE_URL}/academic/manager/score/studentOwnScore.do?moduleId=2020",
    # 考试查询接口
    'exam': f"{BASE_URL}/academic/manager/examstu/studentQueryAllExam.do"
}


# ==================== 解析辅助 ====================
def parse_semesters(html_content: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html_content, 'html.parser')
    options_data = {'years': [], 'terms': []}

    year_select = soup.find('select', {'name': 'year'}) or soup.find('select', id='year')
    if year_select:
        for opt in year_select.find_all('option'):
            if not opt.get_text(strip=True): continue
            options_data['years'].append({
                'value': opt.get('value'),
                'text': opt.get_text(strip=True),
                'selected': opt.get('selected') is not None
            })

    term_select = soup.find('select', {'name': 'term'}) or soup.find('select', id='term')
    if term_select:
        for opt in term_select.find_all('option'):
            if not opt.get_text(strip=True): continue
            options_data['terms'].append({
                'value': opt.get('value'),
                'text': opt.get_text(strip=True),
                'selected': opt.get('selected') is not None
            })

    if not options_data['terms']:
        options_data['terms'] = [
            {'text': '第一学期', 'value': '1'},
            {'text': '第二学期', 'value': '2'}
        ]
    return options_data


def parse_table(html_content: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html_content, 'html.parser')

    error_tags = soup.find_all(string=lambda text: text and isinstance(text, str) and ("评教" in text or "重新登录" in text or "请先" in text))
    if error_tags:
        for tag in error_tags:
            if len(tag.strip()) > 5:
                return {"error": f"系统提示: {tag.strip()}"}

    target_table = soup.find('table', class_='datalist') or soup.find('table', class_='infolist') or soup.find('table', class_='infolist_tab') 
    if not target_table:
        tables = soup.find_all('table')
        if tables:
            tables_with_rows = [(t, len(t.find_all('tr'))) for t in tables]
            if tables_with_rows:
                target_table = max(tables_with_rows, key=lambda x: x[1])[0]

    if not target_table:
        body_text = soup.get_text()
        if "暂无数据" in body_text or "没有数据" in body_text:
            return {"headers": [], "data": []}
        return {"error": "未找到有效数据表格，页面可能已变更或需要特殊权限。"}

    rows = target_table.find_all('tr')
    if len(rows) < 2:
        return {"headers": [], "data": []}

    headers = []
    header_rows = target_table.find_all('tr')[:3]
    real_header_row = None
    for tr in header_rows:
        if tr.find('th'):
            real_header_row = tr
    if not real_header_row:
        real_header_row = target_table.find('tr')

    if real_header_row:
        for cell in real_header_row.find_all(['th', 'td']):
            headers.append(cell.get_text(strip=True))

    data_rows = []
    start_idx = 0
    all_rows = target_table.find_all('tr')
    for i, tr in enumerate(all_rows):
        if tr == real_header_row:
            start_idx = i + 1
            break

    for tr in all_rows[start_idx:]:
        cols = tr.find_all('td')
        if not cols or len(cols) < 2:
            continue
        row_obj = {}
        for idx, col in enumerate(cols):
            key = headers[idx] if idx < len(headers) else f"col_{idx}"
            for br in col.find_all("br"):
                br.replace_with(" ")
            cell_text = col.get_text(separator=' ', strip=True) 
            row_obj[key] = cell_text
        data_rows.append(row_obj)

    return {"headers": headers, "data": data_rows}


# ==================== 提取总页数辅助函数 ====================
def get_total_pages(html_content: str) -> int:
    """解析教务系统底部的分页栏，获取总页数"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        # 寻找包含页码信息的区域，通常类名是 classicLookSummary
        # 文本类似： "共26条，1 / 3页"
        summary_td = soup.find('td', class_='classicLookSummary')
        if summary_td:
            text = summary_td.get_text()
            # 正则匹配：斜杠 / 后面跟着数字，然后是 '页'
            match = re.search(r'/\s*(\d+)\s*页', text)
            if match:
                return int(match.group(1))
    except:
        pass
    return 1


# ==================== 对外功能函数 ====================
def get_options(s: requests.Session) -> Dict[str, Any]:
    target_url = DATA_URLS['score']
    headers = HEADERS.copy()
    headers['Referer'] = f"{BASE_URL}/academic/homepage/index.do"
    try:
        resp = s.get(target_url, headers=headers, timeout=10)
        resp.encoding = resp.apparent_encoding or 'utf-8'
        return parse_semesters(resp.text)
    except:
        return {"years": [], "terms": []}


def query_data(s: requests.Session, type_name: str, year: str, term: str) -> Dict[str, Any]:
    
    url = DATA_URLS.get(type_name)
    if not url:
        return {"error": f"未知的查询类型: {type_name}"}

    request_headers = HEADERS.copy()

    # ==================== 考试查询 (特殊处理：分页抓取) ====================
    if type_name == 'exam':
        request_headers['Referer'] = f"{BASE_URL}/academic/student/exam/index.jsdo?moduleId=2030"
        
        all_exam_data = []
        table_headers = []
        
        try:
            # 1. 访问第一页
            # 这里显式指定每页20条(或者更多)，并指定排序，确保数据一致性
            params = {
                'pagingNumberPerVLID': '20', 
                'sortDirectionVLID': '-1',
                'sortColumnVLID': 's.examRoom.exam.endTime',
                'pagingPageVLID': '1'
            }
            
            resp = s.get(url, params=params, headers=request_headers, timeout=15)
            resp.encoding = resp.apparent_encoding or 'utf-8'
            
            if "防护节点" in resp.text:
                return {"error": "查询被拦截，请重新登录"}
            if "login_frame" in resp.text:
                return {"error": "登录已过期", "code": 401}

            # 解析第一页数据
            first_page_result = parse_table(resp.text)
            if "error" in first_page_result:
                return first_page_result
            
            table_headers = first_page_result.get('headers', [])
            all_exam_data.extend(first_page_result.get('data', []))
            
            # 2. 获取总页数
            total_pages = get_total_pages(resp.text)
            
            # 3. 如果有多页，循环抓取剩余页面
            if total_pages > 1:
                # 限制一下最大页数，防止死循环，比如最多抓10页
                for page_num in range(2, min(total_pages + 1, 11)):
                    params['pagingPageVLID'] = str(page_num)
                    try:
                        page_resp = s.get(url, params=params, headers=request_headers, timeout=10)
                        page_resp.encoding = page_resp.apparent_encoding or 'utf-8'
                        page_result = parse_table(page_resp.text)
                        
                        if page_result.get('data'):
                            all_exam_data.extend(page_result['data'])
                    except Exception as e:
                        print(f"Page {page_num} fetch failed: {e}")
                        continue # 某一页失败不影响整体
            
            return {"headers": table_headers, "data": all_exam_data}
            
        except Exception as e:
            return {"error": f"考试数据获取失败: {str(e)}"}

    # ==================== 课表和成绩查询 (保持不变) ====================
    request_headers['Referer'] = f"{BASE_URL}/academic/homepage/index.do"
    payload: Dict[str, Any] = {
        'year': year,
        'term': term,
    }

    if type_name == 'schedule':
        payload['starttime'] = ''
        payload['endtime'] = ''
    elif type_name == 'score':
        payload['para'] = '0'

    try:
        resp = s.post(url, data=payload, headers=request_headers, timeout=10)
        resp.encoding = resp.apparent_encoding or 'utf-8'
        
        if "防护节点" in resp.text:
             return {"error": "请求被网关拦截，请尝试重新登录"}
        if "login_frame" in resp.text:
             return {"error": "登录已过期", "code": 401}

        return parse_table(resp.text)

    except Exception as e:
        return {"error": f"网络请求异常: {str(e)}"}