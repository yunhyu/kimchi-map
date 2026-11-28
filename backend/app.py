import os
from flask import Flask, request, jsonify
import psycopg
from psycopg.rows import dict_row
app = Flask(__name__)
DISTRICTS = set('dobong nowon gangbuk seongbuk jungnang eunpyeong jongno seodaemun dongdaemun gangseo mapo jung seongdong gwangjin yongsan gangdong yangcheon yeongdeungpo dongjak seocho gangnam songpa guro geumcheon gwanak'.split())
def db():
    return psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row)
@app.get('/api/health')
def health():
    with db() as conn: conn.execute('SELECT 1')
    return jsonify(status='ok')
@app.route('/api/reviews/<district>', methods=['GET','POST'])
def reviews(district):
    if district not in DISTRICTS: return jsonify(error='잘못된 지역'), 404
    if request.method == 'GET':
        with db() as conn:
            rows=conn.execute('SELECT id,district,restaurant,title,rating,price,author,body,created_at::text AS date FROM reviews WHERE district=%s ORDER BY id DESC',(district,)).fetchall()
        return jsonify(rows)
    return save(district)
def save(district=None, review_id=None):
    p=request.get_json(silent=True)
    try:
        assert isinstance(p,dict)
        values=[p[k].strip() for k in ('restaurant','title','body')]
        assert all(0<len(v)<=n for v,n in zip(values,(80,100,3000)))
        author=(p.get('author') or '익명').strip() or '익명'
        rating=int(p['rating']); price=None if p.get('price') in ('',None) else int(p['price'])
        assert len(author)<=30 and 1<=rating<=5 and (price is None or 0<=price<=1000000)
    except (AssertionError,KeyError,TypeError,ValueError,AttributeError): return jsonify(error='입력값을 확인해주세요.'),400
    args=(*values,rating,price,author)
    with db() as conn:
        if review_id is None:
            row=conn.execute('INSERT INTO reviews (restaurant,title,body,rating,price,author,district) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id',(*args,district)).fetchone()
        else:
            row=conn.execute('UPDATE reviews SET restaurant=%s,title=%s,body=%s,rating=%s,price=%s,author=%s WHERE id=%s RETURNING id',(*args,review_id)).fetchone()
    return (jsonify(row),201 if review_id is None else 200) if row else (jsonify(error='후기 없음'),404)
@app.route('/api/review/<int:review_id>',methods=['GET','PUT','DELETE'])
def review(review_id):
    if request.method=='PUT': return save(review_id=review_id)
    with db() as conn:
        if request.method=='DELETE': row=conn.execute('DELETE FROM reviews WHERE id=%s RETURNING id',(review_id,)).fetchone()
        else: row=conn.execute('SELECT id,district,restaurant,title,rating,price,author,body,created_at::text AS date FROM reviews WHERE id=%s',(review_id,)).fetchone()
    return jsonify(row) if row else (jsonify(error='후기 없음'),404)
