import os
import json
import tushare as ts
from datetime import datetime
from flask import Flask, jsonify, render_template_string
import requests

# 配置
TUSHARE_TOKEN = os.environ.get("TUSHARE_TOKEN", "1430dca9cc3419b91928e162935065bcd3531fa82976fee8355d550b")
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

app = Flask(__name__)

# 投资标准
CRITERIA = {
    "min_roe": 15.0,
    "min_gross_margin": 30.0,
    "min_net_margin": 10.0,
    "max_debt_ratio": 60.0,
}

MOAT_INDUSTRIES = {
    "食品饮料": {"brand": True, "switch_cost": True},
    "家电": {"brand": True, "switch_cost": True},
    "医药生物": {"brand": True, "barrier": True},
    "银行": {"barrier": True, "switch_cost": True},
    "保险": {"barrier": True, "switch_cost": True},
    "电子": {"network": True, "barrier": True},
    "计算机": {"network": True, "barrier": True},
    "新能源汽车": {"network": True, "barrier": True},
    "白酒": {"brand": True, "pricing": True},
}

def analyze_stock(ts_code, name, industry):
    result = {
        "ts_code": ts_code,
        "name": name,
        "industry": industry,
        "qualified": False,
        "roe": 0,
        "gross_margin": 0,
        "net_margin": 0,
        "debt_ratio": 0,
        "reasons": []
    }
    try:
        df = pro.fina_indicator(ts_code=ts_code, fields='ts_code,end_date,roe,gross_margin,net_profit_margin,debt_to_assets', limit=1)
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            result["roe"] = float(latest.get('roe', 0) or 0)
            result["gross_margin"] = float(latest.get('gross_margin', 0) or 0)
            result["net_margin"] = float(latest.get('net_profit_margin', 0) or 0)
            result["debt_ratio"] = float(latest.get('debt_to_assets', 0) or 0)
            
            reasons = []
            if result["roe"] >= CRITERIA["min_roe"]:
                reasons.append(f"ROE {result['roe']:.1f}% ≥ 15%")
            if result["gross_margin"] >= CRITERIA["min_gross_margin"]:
                reasons.append(f"毛利率 {result['gross_margin']:.1f}%")
            if result["net_margin"] >= CRITERIA["min_net_margin"]:
                reasons.append(f"净利率 {result['net_margin']:.1f}%")
            if result["debt_ratio"] <= CRITERIA["max_debt_ratio"]:
                reasons.append(f"负债率 {result['debt_ratio']:.1f}%")
            
            result["reasons"] = reasons
            score = 0
            if result["roe"] >= CRITERIA["min_roe"]: score += 2
            if result["gross_margin"] >= CRITERIA["min_gross_margin"]: score += 1
            if result["net_margin"] >= CRITERIA["min_net_margin"]: score += 1
            if result["debt_ratio"] <= CRITERIA["max_debt_ratio"]: score += 1
            if industry in MOAT_INDUSTRIES: score += 1
            result["qualified"] = score >= 4
    except:
        pass
    return result

@app.route('/')
def index():
    return '''
    <h1>价值投资分析系统</h1>
    <p><a href="/api/analyze">点击运行分析</a></p>
    '''

@app.route('/api/analyze')
def analyze():
    try:
        stocks = pro.stock_basic(exchange='', list_status='L', fields='ts_code,name,industry', limit=5000)
        buy_pool = []
        # 随机分析100只
        sample = stocks.sample(min(100, len(stocks))) if len(stocks) > 100 else stocks
        for _, row in sample.iterrows():
            ts_code = row['ts_code']
            name = row.get('name', '')
            industry = row.get('industry', '')
            result = analyze_stock(ts_code, name, industry)
            if result["qualified"]:
                buy_pool.append(result)
        return jsonify({
            "date": datetime.now().strftime("%Y-%m-%d"),
            "principle": "巴菲特原则：时间是好公司的朋友，烂公司的敌人。",
            "total_analyzed": len(sample),
            "qualified_count": len(buy_pool),
            "buy_pool": buy_pool,
            "data_source": "Tushare"
        })
    except Exception as e:
        return jsonify({"error": str(e)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
