from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime, timedelta
from sqlalchemy import BigInteger
import json
import os
from threading import Thread
import time

# Инициализация приложения
app = Flask(__name__, static_folder='static', static_url_path='')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///stellar_clicke.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'

# CORS для работы с Telegram WebApp
CORS(app)

# Инициализация базы данных
db = SQLAlchemy(app)

# ==================== МОДЕЛЬ БАЗЫ ДАННЫХ ====================

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    username = db.Column(db.String(100), nullable=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=True)
    photo_url = db.Column(db.String(500), nullable=True)
    
    # Игровые данные
    balance = db.Column(BigInteger, default=0)
    energy = db.Column(db.Integer, default=100)
    max_energy = db.Column(db.Integer, default=100)
    tap_power = db.Column(db.Integer, default=1)
    passive_income = db.Column(db.Integer, default=0)
    
    # Статистика
    total_clicks = db.Column(BigInteger, default=0)
    today_clicks = db.Column(db.Integer, default=0)
    total_earned = db.Column(BigInteger, default=0)
    today_earned = db.Column(BigInteger, default=0)
    
    # Прогресс
    last_login = db.Column(db.DateTime, default=datetime.utcnow)
    last_click_date = db.Column(db.DateTime, default=datetime.utcnow)
    consecutive_days = db.Column(db.Integer, default=1)
    claimed_days = db.Column(db.Text, default='[]')
    x2_timer = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Улучшения
    tap_level = db.Column(db.Integer, default=1)
    tap_cost = db.Column(db.Integer, default=100)
    energy_level = db.Column(db.Integer, default=1)
    energy_cost = db.Column(db.Integer, default=200)
    passive_level = db.Column(db.Integer, default=0)
    passive_cost = db.Column(db.Integer, default=500)
    
    # Достижения
    achievement_newbie = db.Column(db.Boolean, default=False)
    achievement_amateur = db.Column(db.Boolean, default=False)
    achievement_pro = db.Column(db.Boolean, default=False)
    achievement_clicks_1000 = db.Column(db.Boolean, default=False)
    achievement_clicks_10000 = db.Column(db.Boolean, default=False)
    achievement_clicks_50000 = db.Column(db.Boolean, default=False)
    
    # Миссии
    missions = db.Column(db.Text, default='{"1":{"completed":false,"claimed":false,"progress":0,"reward":100},"2":{"completed":false,"claimed":false,"progress":0,"reward":150},"3":{"completed":false,"claimed":false,"progress":0,"reward":200},"4":{"completed":false,"claimed":false,"progress":0,"reward":500}}')
    
    # История
    history = db.Column(db.Text, default='[]')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'telegram_id': self.telegram_id,
            'username': self.username,
            'first_name': self.first_name,
            'balance': self.balance,
            'energy': self.energy,
            'max_energy': self.max_energy,
            'tap_power': self.tap_power,
            'passive_income': self.passive_income,
            'total_clicks': self.total_clicks,
            'today_clicks': self.today_clicks,
            'total_earned': self.total_earned,
            'today_earned': self.today_earned,
            'consecutive_days': self.consecutive_days,
            'tap_level': self.tap_level,
            'tap_cost': self.tap_cost,
            'energy_level': self.energy_level,
            'energy_cost': self.energy_cost,
            'passive_level': self.passive_level,
            'passive_cost': self.passive_cost,
            'achievements': {
                'newbie': self.achievement_newbie,
                'amateur': self.achievement_amateur,
                'pro': self.achievement_pro,
                'clicks_1000': self.achievement_clicks_1000,
                'clicks_10000': self.achievement_clicks_10000,
                'clicks_50000': self.achievement_clicks_50000
            },
            'claimed_days': json.loads(self.claimed_days),
            'x2_timer': self.x2_timer.isoformat() if self.x2_timer else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def add_to_history(user, message):
    """Добавление записи в историю"""
    try:
        history = json.loads(user.history)
    except:
        history = []
    
    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    history.append(f"[{timestamp}] {message}")
    
    if len(history) > 50:
        history = history[-50:]
    
    user.history = json.dumps(history)

def check_achievements(user):
    """Проверка и выдача достижений"""
    achievements = []
    
    # Balance achievements
    if user.balance >= 1000 and not user.achievement_newbie:
        user.achievement_newbie = True
        achievements.append("Новичок")
        add_to_history(user, "Получено достижение: Новичок")
    
    if user.balance >= 100000 and not user.achievement_amateur:
        user.achievement_amateur = True
        achievements.append("Любитель")
        add_to_history(user, "Получено достижение: Любитель")
    
    if user.balance >= 1000000 and not user.achievement_pro:
        user.achievement_pro = True
        achievements.append("Профессионал")
        add_to_history(user, "Получено достижение: Профессионал")
    
    # Click achievements
    if user.total_clicks >= 1000 and not user.achievement_clicks_1000:
        user.achievement_clicks_1000 = True
        achievements.append("Кликер")
        add_to_history(user, "Получено достижение: Кликер (1000 кликов)")
    
    if user.total_clicks >= 10000 and not user.achievement_clicks_10000:
        user.achievement_clicks_10000 = True
        achievements.append("Тап-мастер")
        add_to_history(user, "Получено достижение: Тап-мастер (10000 кликов)")
    
    if user.total_clicks >= 50000 and not user.achievement_clicks_50000:
        user.achievement_clicks_50000 = True
        achievements.append("Легенда")
        add_to_history(user, "Получено достижение: Легенда (50000 кликов)")
    
    return achievements

def update_daily_stats(user):
    """Обновление ежедневной статистики"""
    today = datetime.utcnow().date()
    last_click_date = user.last_click_date.date() if user.last_click_date else None
    
    if last_click_date != today:
        if last_click_date == (today - timedelta(days=1)):
            user.consecutive_days += 1
        elif last_click_date < (today - timedelta(days=1)):
            user.consecutive_days = 1
        
        user.today_clicks = 0
        user.today_earned = 0
        user.last_click_date = datetime.utcnow()

# ==================== API ENDPOINTS ====================

@app.route('/')
def index():
    
    """Главная страница - отдаёт HTML файл"""
    return send_from_directory('static', 'index.html', )

@app.route('/api/user/init', methods=['POST'])
def init_user():
    """Инициализация или получение пользователя"""
    data = request.get_json()
    
    telegram_id = data.get('telegram_id')
    username = data.get('username')
    first_name = data.get('first_name')
    last_name = data.get('last_name')
    photo_url = data.get('photo_url')
    
    if not telegram_id or not first_name:
        return jsonify({'status': 'error', 'message': 'telegram_id и first_name обязательны'}), 400
    
    user = User.query.filter_by(telegram_id=telegram_id).first()
    
    if not user:
        # Создаем нового пользователя
        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            photo_url=photo_url
        )
        db.session.add(user)
        add_to_history(user, "Игрок начал игру")
    else:
        # Обновляем информацию
        user.username = username
        user.first_name = first_name
        user.last_name = last_name
        if photo_url:
            user.photo_url = photo_url
    
    update_daily_stats(user)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'user': user.to_dict()
    })

@app.route('/api/click', methods=['POST'])
def handle_click():
    """Обработка кликов"""
    data = request.get_json()
    telegram_id = data.get('telegram_id')
    clicks = data.get('clicks', 1)
    
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    # Проверка энергии
    if user.energy < 1:
        return jsonify({
            'status': 'error',
            'message': 'Недостаточно энергии'
        })
    
    # Расчет заработка (x2 если активно)
    now = datetime.utcnow()
    time_since_x2 = (now - user.x2_timer).total_seconds()
    cycle_position = time_since_x2 % 600  # 10 минут = 600 секунд
    x2_active = cycle_position < 60  # Первая минута цикла
    
    multiplier = 2 if x2_active else 1
    earned = user.tap_power * clicks * multiplier
    
    # Обновление данных
    user.balance += earned
    user.energy -= 0.5 * clicks
    user.total_clicks += clicks
    user.today_clicks += clicks
    user.total_earned += earned
    user.today_earned += earned
    
    # Проверка достижений
    achievements = check_achievements(user)
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'earned': earned,
        'new_balance': user.balance,
        'energy': user.energy,
        'x2_active': x2_active,
        'achievements': achievements
    })

@app.route('/api/upgrade', methods=['POST'])
def handle_upgrade():
    """Покупка улучшений"""
    data = request.get_json()
    telegram_id = data.get('telegram_id')
    upgrade_type = data.get('upgrade_type')
    
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    if upgrade_type == 'tap':
        cost = user.tap_cost
        if user.balance < cost:
            return jsonify({'status': 'error', 'message': 'Недостаточно звезд'})
        
        user.balance -= cost
        user.tap_power += 1
        user.tap_level += 1
        
        # Обновление прогресса миссий
        missions = json.loads(user.missions)
        for i in range(1, 5):
            if not missions[str(i)]['completed']:
                missions[str(i)]['progress'] += 1
                if missions[str(i)]['progress'] >= 5:
                    missions[str(i)]['completed'] = True
        user.missions = json.dumps(missions)
        
        if user.tap_level % 5 == 0:
            user.tap_cost *= 2
        
        add_to_history(user, f"Улучшена сила тапа до уровня {user.tap_level}")
        
    elif upgrade_type == 'energy':
        cost = user.energy_cost
        if user.balance < cost:
            return jsonify({'status': 'error', 'message': 'Недостаточно звезд'})
        
        user.balance -= cost
        user.max_energy += 10
        user.energy += 10
        user.energy_level += 1
        
        if user.energy_level % 5 == 0:
            user.energy_cost *= 2
        
        add_to_history(user, f"Улучшена энергия до уровня {user.energy_level}")
        
    elif upgrade_type == 'passive':
        cost = user.passive_cost
        if user.balance < cost:
            return jsonify({'status': 'error', 'message': 'Недостаточно звезд'})
        
        user.balance -= cost
        user.passive_income += 1
        user.passive_level += 1
        
        if user.passive_level % 5 == 0:
            user.passive_cost *= 2
        
        add_to_history(user, f"Улучшен пассивный доход до уровня {user.passive_level}")
    else:
        return jsonify({'status': 'error', 'message': 'Неверный тип улучшения'}), 400
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'new_balance': user.balance,
        'upgrade': {
            'type': upgrade_type,
            'level': getattr(user, f'{upgrade_type}_level'),
            'cost': getattr(user, f'{upgrade_type}_cost')
        }
    })

@app.route('/api/daily-reward', methods=['POST'])
def claim_daily_reward():
    """Получение ежедневной награды"""
    data = request.get_json()
    telegram_id = data.get('telegram_id')
    day = data.get('day')
    
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    claimed_days = json.loads(user.claimed_days)
    
    if day in claimed_days:
        return jsonify({'status': 'error', 'message': 'Награда уже получена'})
    
    if day != user.consecutive_days:
        return jsonify({'status': 'error', 'message': 'Неверный день'})
    
    reward = day * 100
    user.balance += reward
    claimed_days.append(day)
    user.claimed_days = json.dumps(claimed_days)
    user.consecutive_days += 1
    
    add_to_history(user, f"Получена ежедневная награда за день {day}: {reward} ⭐")
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'reward': reward,
        'new_balance': user.balance,
        'consecutive_days': user.consecutive_days
    })

@app.route('/api/mission/claim', methods=['POST'])
def claim_mission():
    """Получение награды за миссию"""
    data = request.get_json()
    telegram_id = data.get('telegram_id')
    mission_id = data.get('mission_id')
    
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    missions = json.loads(user.missions)
    mission = missions.get(str(mission_id))
    
    if not mission:
        return jsonify({'status': 'error', 'message': 'Миссия не найдена'}), 404
    
    if mission['claimed']:
        return jsonify({'status': 'error', 'message': 'Награда уже получена'})
    
    if not mission['completed']:
        return jsonify({'status': 'error', 'message': 'Миссия не выполнена'})
    
    user.balance += mission['reward']
    mission['claimed'] = True
    user.missions = json.dumps(missions)
    
    add_to_history(user, f"Выполнена миссия {mission_id}: {mission['reward']} ⭐")
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'reward': mission['reward'],
        'new_balance': user.balance
    })

@app.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    """Получение таблицы лидеров"""
    limit = request.args.get('limit', 10, type=int)
    
    users = User.query.order_by(User.balance.desc()).limit(limit).all()
    
    leaderboard = []
    for i, user in enumerate(users, 1):
        # Проверка активности (за последние 7 дней)
        is_active = (datetime.utcnow() - user.last_login).total_seconds() < (7 * 24 * 60 * 60)
        
        leaderboard.append({
            'rank': i,
            'username': user.first_name + (f" {user.last_name}" if user.last_name else ""),
            'balance': user.balance,
            'telegram_id': user.telegram_id,
            'is_active': is_active
        })
    
    return jsonify({
        'status': 'success',
        'leaderboard': leaderboard
    })

@app.route('/api/user/<telegram_id>/stats', methods=['GET'])
def get_user_stats(telegram_id):
    """Получение статистики пользователя"""
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    return jsonify({
        'status': 'success',
        'stats': {
            'total_clicks': user.total_clicks,
            'today_clicks': user.today_clicks,
            'total_earned': user.total_earned,
            'today_earned': user.today_earned,
            'balance': user.balance,
            'tap_power': user.tap_power,
            'passive_income': user.passive_income
        }
    })

@app.route('/api/user/<telegram_id>/history', methods=['GET'])
def get_user_history(telegram_id):
    """Получение истории пользователя"""
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    try:
        history = json.loads(user.history)
    except:
        history = []
    
    limit = request.args.get('limit', 50, type=int)
    
    return jsonify({
        'status': 'success',
        'history': history[-limit:]
    })

@app.route('/api/user/<telegram_id>/missions', methods=['GET'])
def get_user_missions(telegram_id):
    """Получение миссий пользователя"""
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 404
    
    missions = json.loads(user.missions)
    
    return jsonify({
        'status': 'success',
        'missions': missions
    })

# ==================== ФОНОВЫЕ ЗАДАЧИ ====================

def regenerate_energy():
    """Фоновая задача для регенерации энергии"""
    with app.app_context():
        users = User.query.all()
        for user in users:
            if user.energy < user.max_energy:
                user.energy = min(user.energy + 1, user.max_energy)
        db.session.commit()

def add_passive_income():
    """Фоновая задача для пассивного дохода"""
    with app.app_context():
        users = User.query.filter(User.passive_income > 0).all()
        for user in users:
            user.balance += user.passive_income
            user.total_earned += user.passive_income
            user.today_earned += user.passive_income
        db.session.commit()

def background_tasks():
    """Запуск фоновых задач"""
    while True:
        time.sleep(30)  # Каждые 30 секунд
        regenerate_energy()
        
        time.sleep(1)  # Каждую секунду
        add_passive_income()

# ==================== ЗАПУСК ПРИЛОЖЕНИЯ ====================

if __name__ == '__main__':
    # Создание таблиц базы данных
    with app.app_context():
        db.create_all()
        print("✅ База данных создана!")
    
    # Запуск фоновых задач в отдельном потоке
    bg_thread = Thread(target=background_tasks, daemon=True)
    bg_thread.start()
    print("🔄 Фоновые задачи запущены!")
    
    # Запуск сервера
    print("🚀 Stellar Clicke API запущен!")
    print("📊 База данных: SQLite")
    print("🔗 API: http://localhost:5000/api")
    print("🌐 Web App: http://localhost:5000")
    
    app.run(host='0.0.0.0', port=5000, debug=True)