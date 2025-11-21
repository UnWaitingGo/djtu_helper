from flask import Flask, render_template, request, session, jsonify, send_file, redirect
from io import BytesIO

from login import (
    get_session as get_login_session,
    save_session as save_login_session,
    fetch_captcha,
    perform_login,
)
from scrape import (
    get_options as scrape_get_options,
    query_data as scrape_query_data,
)



app = Flask(__name__)
app.secret_key = 'djtu_secret_key_random_string_v2'

from timetable import timetable_bp
app.register_blueprint(timetable_bp)
# ==================== 路由 ====================
@app.route('/')
def index():
    return render_template('login.html')


@app.route('/api/captcha')
def get_captcha():
    s = get_login_session()
    try:
        img_bytes = fetch_captcha(s)
        save_login_session(s)
        return send_file(BytesIO(img_bytes), mimetype='image/jpeg')
    except Exception:
        return "", 500


@app.route('/api/login', methods=['POST'])
def login_api():
    data = request.json
    s = get_login_session()
    try:
        result = perform_login(s, data.get('username'), data.get('password'), data.get('captcha'))
        if not result.get('success'):
            return jsonify(result)
        save_login_session(s)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "message": f"登录失败: {str(e)}"})


@app.route('/dashboard')
def dashboard():
    if 'cookies' not in session:
        return redirect('/')
    return render_template('dashboard.html')


@app.route('/api/options')
def get_options():
    if 'cookies' not in session or not session['cookies']:
        return jsonify({"error": "未登录，请先登录"})
    s = get_login_session()
    try:
        options = scrape_get_options(s)
        save_login_session(s)
        return jsonify(options)
    except Exception as e:
        return jsonify({"error": str(e), "years": [], "terms": []})


@app.route('/api/query/<type_name>', methods=['POST'])
def query(type_name):
    if 'cookies' not in session or not session['cookies']:
        return jsonify({"error": "未登录，请先登录"})
    s = get_login_session()
    req_data = request.json or {}
    year = req_data.get('year', '')
    term = req_data.get('term', '')
    try:
        result = scrape_query_data(s, type_name, year, term)
        save_login_session(s)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"系统内部错误: {str(e)}"})



if __name__ == '__main__':
    app.run(debug=True, port=5000)