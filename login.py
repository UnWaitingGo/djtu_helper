import requests
import hashlib
from io import BytesIO
from flask import session
from requests.cookies import cookiejar_from_dict

# ==================== 配置信息（登录相关） ====================
BASE_URL = "http://jw.djtu.edu.cn"
INDEX_URL = f"{BASE_URL}/homepage/index.do"
CAPTCHA_URL = f"{BASE_URL}/academic/getCaptcha.do"
LOGIN_URL = f"{BASE_URL}/academic/j_acegi_security_check"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": f"{BASE_URL}/academic/index_new.jsp",
}


# ==================== 登录辅助函数 ====================
def encrypt_password(password: str) -> str:
    md5_1 = hashlib.md5(password.encode('utf-8')).hexdigest()
    md5_2 = hashlib.md5(md5_1.encode('utf-8')).hexdigest()
    return md5_2


def get_session() -> requests.Session:
    """获取或创建 requests.Session，并从 Flask session 恢复 cookies。"""
    s = requests.Session()
    if 'cookies' in session and session['cookies']:
        s.cookies = cookiejar_from_dict(session['cookies'])
    return s


def save_session(s: requests.Session) -> None:
    """将 requests.Session 的 cookies 保存到 Flask session 中。"""
    cookie_dict = {}
    for cookie in s.cookies:
        cookie_dict[cookie.name] = cookie.value
    session['cookies'] = cookie_dict


def fetch_captcha(s: requests.Session) -> bytes:
    """访问首页初始化后获取验证码图片字节。可能更新会话 Cookies。"""
    s.get(INDEX_URL, headers=HEADERS, timeout=5)
    img_resp = s.get(CAPTCHA_URL, headers=HEADERS, timeout=5)
    return img_resp.content


def perform_login(s: requests.Session, username: str, password: str, captcha: str) -> dict:
    """执行登录，返回 {success: bool, message: str}。
    不直接持久化 cookies，由调用方决定是否保存。
    """
    login_data = {
        'groupId': '',
        'j_username': username,
        'j_password': encrypt_password(password),
        'j_captcha': captcha,
        'login': '登录'
    }

    resp = s.post(LOGIN_URL, data=login_data, headers=HEADERS, allow_redirects=True)
    resp.encoding = resp.apparent_encoding or 'utf-8'

    # 常见失败提示
    if "验证码错误" in resp.text or "验证码不正确" in resp.text:
        return {"success": False, "message": "验证码错误"}
    if "密码错误" in resp.text or "用户名或密码错误" in resp.text or "用户不存在" in resp.text:
        return {"success": False, "message": "账号或者密码错误"}
    if "login_frame" in resp.text or "用户登录" in resp.text:
        # 未通过登录页面，统一按账号或密码错误处理
        return {"success": False, "message": "账号或者密码错误"}

    # 进一步验证登录是否成功
    test_resp = s.get(f"{BASE_URL}/academic/index_new.jsp", headers=HEADERS, timeout=5)
    if "login_frame" in test_resp.text or "用户登录" in test_resp.text:
        return {"success": False, "message": "账号或者密码错误"}

    return {"success": True}