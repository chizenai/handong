import pygame
import sqlite3
import random
import sys
import os

# 初始化pygame
pygame.init()

# 常量定义
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
DARK_GRAY = (100, 100, 100)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
BROWN = (139, 69, 19)
LIGHT_BLUE = (173, 216, 230)
DARK_BLUE = (0, 0, 139)

# 字体 - 使用支持中文的字体
def get_chinese_font(size):
    font_paths = [
        'C:/Windows/Fonts/msyh.ttc',  # 微软雅黑
        'C:/Windows/Fonts/simhei.ttf',  # 黑体
        'C:/Windows/Fonts/simsun.ttc',  # 宋体
        '/System/Library/Fonts/PingFang.ttc',  # macOS
        '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',  # Linux
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return pygame.font.Font(font_path, size)
            except:
                continue
    
    return pygame.font.SysFont('Arial', size)

FONT_SMALL = get_chinese_font(20)
FONT_MEDIUM = get_chinese_font(28)
FONT_LARGE = get_chinese_font(40)

class Database:
    def __init__(self, db_name='survival_game.db'):
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 创建玩家状态表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS player_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day INTEGER DEFAULT 1,
                health INTEGER DEFAULT 100,
                hunger INTEGER DEFAULT 100,
                coins INTEGER DEFAULT 10,
                firewood INTEGER DEFAULT 1,
                is_alive BOOLEAN DEFAULT 1
            )
        ''')
        
        # 创建物品库存表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT UNIQUE,
                quantity INTEGER DEFAULT 0,
                description TEXT,
                effect TEXT
            )
        ''')
        
        # 创建商店物品表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shop_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT UNIQUE,
                price INTEGER,
                description TEXT,
                effect TEXT
            )
        ''')
        
        # 创建对话剧情表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dialogues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day INTEGER,
                dialogue_order INTEGER,
                speaker TEXT,
                text TEXT,
                options TEXT,
                next_dialogue INTEGER
            )
        ''')
        
        # 创建奇遇事件表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_name TEXT UNIQUE,
                description TEXT,
                reward TEXT,
                probability REAL
            )
        ''')
        
        # 初始化商店物品
        shop_items_data = [
            ('面包', 2, '恢复20点饱食度', 'hunger:20'),
            ('矿泉水', 1, '恢复15点饱食度', 'hunger:15'),
            ('木柴', 3, '生火取暖，度过寒冷夜晚', 'firewood:1'),
            ('生命药水', 10, '恢复50点生命值', 'health:50'),
            ('急救包', 5, '恢复25点生命值', 'health:25'),
            ('罐头食品', 5, '恢复30点饱食度', 'hunger:30')
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO shop_items (item_name, price, description, effect)
            VALUES (?, ?, ?, ?)
        ''', shop_items_data)
        
        # 初始化奇遇事件
        events_data = [
            ('废弃小屋', '你发现了一间废弃的小屋，里面有一些物资。', 'coins:5,item:面包', 0.3),
            ('友善的旅人', '一位友善的旅人分享了他的补给品。', 'coins:3,item:矿泉水', 0.25),
            ('神秘宝箱', '你发现了一个被遗弃的宝箱！', 'coins:10,item:生命药水', 0.1),
            ('结冰的湖面', '你在结冰的湖面上找到了一些被遗弃的物资。', 'coins:4,item:木柴', 0.2),
            ('废弃的营地', '一个废弃的营地，里面还有一些有用的东西。', 'coins:6,item:罐头食品', 0.15)
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO events (event_name, description, reward, probability)
            VALUES (?, ?, ?, ?)
        ''', events_data)
        
        # 初始化对话剧情
        dialogues_data = [
            # 第1天
            (1, 1, '旁白', '这是一个寒冷的冬天，暴风雪已经持续了好几天。你独自一人在这片荒凉的土地上，必须想办法生存100天。', None, 2),
            (1, 2, '旁白', '你的背包里只有少量的补给：一块面包、一瓶水和一些木柴。', None, 3),
            (1, 3, '旁白', '你需要找到更多的物资，保持温暖，才能在这个严酷的冬天生存下去。', '{"开始新的一天": "next_day"}', None),
            
            # 第2天
            (2, 1, '旁白', '第二天的清晨，阳光微弱地透过云层。你感到饥饿和寒冷。', None, 2),
            (2, 2, '旁白', '远处似乎有一些废弃的建筑，也许那里有一些有用的物资。', None, 3),
            (2, 3, '旁白', '你决定先做什么？', '{"去探索": "explore", "去商店看看": "shop", "使用物品": "use_item"}', None),
            
            # 通用对话模板
            (0, 1, '旁白', '新的一天开始了。寒冷的空气让你瑟瑟发抖。', None, 2),
            (0, 2, '旁白', '你需要今天找到足够的食物和燃料，否则很难熬过这个冬天。', '{"探索物资": "explore", "访问商店": "shop", "使用物品": "use_item"}', None)
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO dialogues (day, dialogue_order, speaker, text, options, next_dialogue)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', dialogues_data)
        
        # 初始化玩家状态
        cursor.execute('SELECT COUNT(*) FROM player_state')
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO player_state (day, health, hunger, coins, firewood, is_alive)
                VALUES (1, 100, 100, 10, 1, 1)
            ''')
            
            # 初始化库存
            inventory_data = [
                ('面包', 1, '恢复20点饱食度', 'hunger:20'),
                ('矿泉水', 1, '恢复15点饱食度', 'hunger:15')
            ]
            cursor.executemany('''
                INSERT OR IGNORE INTO inventory (item_name, quantity, description, effect)
                VALUES (?, ?, ?, ?)
            ''', inventory_data)
        
        conn.commit()
        conn.close()
    
    def get_player_state(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM player_state ORDER BY id DESC LIMIT 1')
        result = cursor.fetchone()
        conn.close()
        if result:
            return {
                'id': result[0],
                'day': result[1],
                'health': result[2],
                'hunger': result[3],
                'coins': result[4],
                'firewood': result[5],
                'is_alive': result[6]
            }
        return None
    
    def update_player_state(self, **kwargs):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        set_clauses = []
        values = []
        
        for key, value in kwargs.items():
            set_clauses.append(f'{key} = ?')
            values.append(value)
        
        values.append(1)  # 假设只有一个玩家
        
        cursor.execute(f'''
            UPDATE player_state SET {', '.join(set_clauses)} WHERE id = ?
        ''', values)
        
        conn.commit()
        conn.close()
    
    def get_inventory(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM inventory WHERE quantity > 0')
        result = cursor.fetchall()
        conn.close()
        
        inventory = []
        for row in result:
            inventory.append({
                'id': row[0],
                'item_name': row[1],
                'quantity': row[2],
                'description': row[3],
                'effect': row[4]
            })
        return inventory
    
    def add_to_inventory(self, item_name, quantity=1):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT quantity FROM inventory WHERE item_name = ?', (item_name,))
        result = cursor.fetchone()
        
        if result:
            new_quantity = result[0] + quantity
            cursor.execute('UPDATE inventory SET quantity = ? WHERE item_name = ?', (new_quantity, item_name))
        else:
            cursor.execute('''
                INSERT INTO inventory (item_name, quantity, description, effect)
                SELECT item_name, ?, description, effect FROM shop_items WHERE item_name = ?
            ''', (quantity, item_name))
        
        conn.commit()
        conn.close()
    
    def remove_from_inventory(self, item_name, quantity=1):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT quantity FROM inventory WHERE item_name = ?', (item_name,))
        result = cursor.fetchone()
        
        if result and result[0] >= quantity:
            new_quantity = result[0] - quantity
            if new_quantity > 0:
                cursor.execute('UPDATE inventory SET quantity = ? WHERE item_name = ?', (new_quantity, item_name))
            else:
                cursor.execute('DELETE FROM inventory WHERE item_name = ?', (item_name,))
            conn.commit()
            conn.close()
            return True
        
        conn.close()
        return False
    
    def get_shop_items(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shop_items')
        result = cursor.fetchall()
        conn.close()
        
        items = []
        for row in result:
            items.append({
                'id': row[0],
                'item_name': row[1],
                'price': row[2],
                'description': row[3],
                'effect': row[4]
            })
        return items
    
    def get_dialogue(self, day, dialogue_order):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM dialogues WHERE (day = ? OR day = 0) AND dialogue_order = ?
            ORDER BY day DESC LIMIT 1
        ''', (day, dialogue_order))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'day': result[1],
                'dialogue_order': result[2],
                'speaker': result[3],
                'text': result[4],
                'options': result[5],
                'next_dialogue': result[6]
            }
        return None
    
    def get_random_event(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM events')
        events = cursor.fetchall()
        conn.close()
        
        event_list = []
        for event in events:
            event_list.append({
                'id': event[0],
                'event_name': event[1],
                'description': event[2],
                'reward': event[3],
                'probability': event[4]
            })
        
        # 根据概率随机选择事件
        rand_num = random.random()
        cumulative = 0
        for event in event_list:
            cumulative += event['probability']
            if rand_num <= cumulative:
                return event
        
        return random.choice(event_list) if event_list else None


class GameState:
    MAIN_MENU = 'main_menu'
    PLAYING = 'playing'
    SHOP = 'shop'
    INVENTORY = 'inventory'
    EXPLORING = 'exploring'
    EVENT = 'event'
    DAILY_SETTLEMENT = 'daily_settlement'
    GAME_OVER = 'game_over'
    VICTORY = 'victory'


class Button:
    def __init__(self, x, y, width, height, text, color=GRAY, hover_color=DARK_GRAY, text_color=BLACK, callback=None, callback_args=()):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.font = FONT_MEDIUM
        self.callback = callback
        self.callback_args = callback_args
    
    def draw(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        if self.rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, self.hover_color, self.rect)
        else:
            pygame.draw.rect(screen, self.color, self.rect)
        
        pygame.draw.rect(screen, BLACK, self.rect, 2)
        
        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
    
    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                if self.callback:
                    self.callback(*self.callback_args)
                return True
        return False


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption('寒冬生存100天')
        self.clock = pygame.time.Clock()
        self.db = Database()
        
        self.state = GameState.MAIN_MENU
        self.current_day = 1
        self.current_dialogue_order = 1
        self.dialogue_text = ''
        self.dialogue_options = {}
        self.selected_option = 0
        
        # UI元素
        self.buttons = []
        self.scroll_offset = 0
        
        # 游戏消息
        self.message = ''
        self.message_timer = 0
        
        # 探索结果
        self.explore_result = ''
        self.event_data = None
        
        # 初始化游戏
        self.reset_game()
    
    def reset_game(self):
        # 清除现有数据库，重新开始
        if os.path.exists('survival_game.db'):
            os.remove('survival_game.db')
        
        self.db = Database()
        player_state = self.db.get_player_state()
        if player_state:
            self.current_day = player_state['day']
        self.current_dialogue_order = 1
        self.load_dialogue()
        self.explore_result = ''
        self.event_data = None
        self.message = ''
        self.message_timer = 0
        self.selected_option = 0
    
    def load_dialogue(self):
        dialogue = self.db.get_dialogue(self.current_day, self.current_dialogue_order)
        if dialogue:
            self.dialogue_text = dialogue['text']
            if dialogue['options']:
                import json
                self.dialogue_options = json.loads(dialogue['options'])
            else:
                self.dialogue_options = {}
            self.selected_option = 0
    
    def show_message(self, message):
        self.message = message
        self.message_timer = 180  # 3秒
    
    def update(self):
        if self.message_timer > 0:
            self.message_timer -= 1
            if self.message_timer == 0:
                self.message = ''
    
    def go_to_main_menu(self):
        self.state = GameState.MAIN_MENU
        self.buttons = []
    
    def draw_main_menu(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 标题
        title_text = FONT_LARGE.render('寒冬生存100天', True, DARK_BLUE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4))
        self.screen.blit(title_text, title_rect)
        
        # 副标题
        subtitle_text = FONT_MEDIUM.render('在严酷的寒冬中生存', True, DARK_BLUE)
        subtitle_rect = subtitle_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        # 按钮
        if not self.buttons:
            self.buttons = [
                Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2, 200, 50, '开始游戏', GREEN, (0, 200, 0), 
                       callback=lambda: setattr(self, 'state', GameState.PLAYING)),
                Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 70, 200, 50, '退出游戏', RED, (200, 0, 0),
                       callback=lambda: (pygame.quit(), sys.exit()))
            ]
        
        for button in self.buttons:
            button.draw(self.screen)
    
    def draw_playing(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 绘制状态栏
        self.draw_status_bar()
        
        # 绘制对话框
        self.draw_dialogue_box()
        
        # 绘制消息
        if self.message:
            message_text = FONT_MEDIUM.render(self.message, True, RED)
            message_rect = message_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100))
            self.screen.blit(message_text, message_rect)
        
        # 返回主页按钮
        back_button = Button(650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY, callback=self.go_to_main_menu)
        back_button.draw(self.screen)
        # 将返回按钮添加到按钮列表以便检测点击
        if self.buttons and self.buttons[-1] != back_button:
            self.buttons.append(back_button)
    
    def draw_status_bar(self):
        player_state = self.db.get_player_state()
        if not player_state:
            return
        
        # 背景
        status_rect = pygame.Rect(10, 10, SCREEN_WIDTH - 20, 120)
        pygame.draw.rect(self.screen, GRAY, status_rect)
        pygame.draw.rect(self.screen, BLACK, status_rect, 2)
        
        # 天数
        day_text = FONT_MEDIUM.render(f'第 {player_state["day"]} 天 / 100天', True, BLACK)
        self.screen.blit(day_text, (20, 20))
        
        # 金币
        coins_text = FONT_SMALL.render(f'金币: {player_state["coins"]}', True, BLACK)
        self.screen.blit(coins_text, (600, 20))
        
        # 生命值条
        health_label = FONT_SMALL.render('生命值:', True, BLACK)
        self.screen.blit(health_label, (20, 60))
        
        health_bar_rect = pygame.Rect(100, 60, 200, 25)
        pygame.draw.rect(self.screen, BLACK, health_bar_rect, 2)
        
        health_fill = (player_state['health'] / 100) * 200
        health_fill_rect = pygame.Rect(100, 60, health_fill, 25)
        pygame.draw.rect(self.screen, RED if player_state['health'] < 30 else GREEN, health_fill_rect)
        
        health_text = FONT_SMALL.render(f'{player_state["health"]}/100', True, BLACK)
        self.screen.blit(health_text, (220, 62))
        
        # 饱食度条
        hunger_label = FONT_SMALL.render('饱食度:', True, BLACK)
        self.screen.blit(hunger_label, (400, 60))
        
        hunger_bar_rect = pygame.Rect(480, 60, 200, 25)
        pygame.draw.rect(self.screen, BLACK, hunger_bar_rect, 2)
        
        hunger_fill = (player_state['hunger'] / 100) * 200
        hunger_fill_rect = pygame.Rect(480, 60, hunger_fill, 25)
        pygame.draw.rect(self.screen, BROWN if player_state['hunger'] < 30 else (255, 165, 0), hunger_fill_rect)
        
        hunger_text = FONT_SMALL.render(f'{player_state["hunger"]}/100', True, BLACK)
        self.screen.blit(hunger_text, (600, 62))
        
        # 木柴数量
        firewood_text = FONT_SMALL.render(f'木柴: {player_state["firewood"]}', True, BLACK)
        self.screen.blit(firewood_text, (20, 100))
    
    def draw_dialogue_box(self):
        # 对话框背景
        dialogue_rect = pygame.Rect(10, 150, SCREEN_WIDTH - 20, 300)
        pygame.draw.rect(self.screen, WHITE, dialogue_rect)
        pygame.draw.rect(self.screen, BLACK, dialogue_rect, 2)
        
        # 对话文本
        if self.dialogue_text:
            # 自动换行（处理中文）
            lines = []
            current_line = ''
            
            for char in self.dialogue_text:
                test_line = current_line + char
                if FONT_SMALL.size(test_line)[0] <= SCREEN_WIDTH - 60:
                    current_line = test_line
                else:
                    lines.append(current_line)
                    current_line = char
            lines.append(current_line)
            
            y_offset = 170
            for line in lines:
                text_surface = FONT_SMALL.render(line, True, BLACK)
                self.screen.blit(text_surface, (30, y_offset))
                y_offset += 30
        
        # 选项
        if self.dialogue_options:
            options_list = list(self.dialogue_options.keys())
            y_offset = 350
            
            for i, option in enumerate(options_list):
                option_rect = pygame.Rect(30, y_offset, SCREEN_WIDTH - 80, 40)
                
                if i == self.selected_option:
                    pygame.draw.rect(self.screen, DARK_GRAY, option_rect)
                else:
                    pygame.draw.rect(self.screen, GRAY, option_rect)
                
                pygame.draw.rect(self.screen, BLACK, option_rect, 2)
                
                option_text = FONT_SMALL.render(option, True, BLACK)
                self.screen.blit(option_text, (40, y_offset + 10))
                
                y_offset += 50
    
    def draw_shop(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 状态栏
        self.draw_status_bar()
        
        # 商店标题
        title_text = FONT_LARGE.render('商店', True, DARK_BLUE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title_text, title_rect)
        
        # 商店物品
        shop_items = self.db.get_shop_items()
        player_state = self.db.get_player_state()
        
        y_offset = 200
        self.buttons = []
        
        for i, item in enumerate(shop_items):
            # 物品背景
            item_rect = pygame.Rect(50, y_offset, SCREEN_WIDTH - 100, 60)
            pygame.draw.rect(self.screen, WHITE, item_rect)
            pygame.draw.rect(self.screen, BLACK, item_rect, 2)
            
            # 物品名称
            name_text = FONT_MEDIUM.render(item['item_name'], True, BLACK)
            self.screen.blit(name_text, (70, y_offset + 10))
            
            # 物品描述
            desc_text = FONT_SMALL.render(item['description'], True, DARK_GRAY)
            self.screen.blit(desc_text, (70, y_offset + 35))
            
            # 价格
            price_text = FONT_MEDIUM.render(f'{item["price"]} 金币', True, BLUE)
            self.screen.blit(price_text, (400, y_offset + 15))
            
            # 购买按钮
            can_buy = player_state['coins'] >= item['price']
            buy_button = Button(550, y_offset + 10, 100, 40, '购买', 
                                GREEN if can_buy else GRAY, 
                                (0, 200, 0) if can_buy else GRAY,
                                callback=self.buy_item, callback_args=(item,))
            self.buttons.append(buy_button)
            
            y_offset += 80
        
        # 返回按钮
        back_button = Button(SCREEN_WIDTH // 2 - 75, y_offset + 20, 150, 40, '返回', GRAY, DARK_GRAY,
                             callback=lambda: setattr(self, 'state', GameState.PLAYING))
        self.buttons.append(back_button)
        
        # 返回主页按钮
        home_button = Button(650, y_offset + 20, 120, 40, '返回主页', GRAY, DARK_GRAY,
                            callback=self.go_to_main_menu)
        self.buttons.append(home_button)
        
        for button in self.buttons:
            button.draw(self.screen)
        
        # 消息
        if self.message:
            message_text = FONT_MEDIUM.render(self.message, True, RED if '不足' in self.message else GREEN)
            message_rect = message_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset + 100))
            self.screen.blit(message_text, message_rect)
    
    def draw_inventory(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 状态栏
        self.draw_status_bar()
        
        # 库存标题
        title_text = FONT_LARGE.render('背包', True, DARK_BLUE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title_text, title_rect)
        
        # 库存物品
        inventory = self.db.get_inventory()
        
        y_offset = 200
        self.buttons = []
        
        if not inventory:
            empty_text = FONT_MEDIUM.render('背包是空的', True, DARK_GRAY)
            empty_rect = empty_text.get_rect(center=(SCREEN_WIDTH // 2, 300))
            self.screen.blit(empty_text, empty_rect)
        else:
            for i, item in enumerate(inventory):
                # 物品背景
                item_rect = pygame.Rect(50, y_offset, SCREEN_WIDTH - 100, 60)
                pygame.draw.rect(self.screen, WHITE, item_rect)
                pygame.draw.rect(self.screen, BLACK, item_rect, 2)
                
                # 物品名称
                name_text = FONT_MEDIUM.render(f"{item['item_name']} x{item['quantity']}", True, BLACK)
                self.screen.blit(name_text, (70, y_offset + 10))
                
                # 物品描述
                desc_text = FONT_SMALL.render(item['description'], True, DARK_GRAY)
                self.screen.blit(desc_text, (70, y_offset + 35))
                
                # 使用按钮
                use_button = Button(550, y_offset + 10, 100, 40, '使用', GREEN, (0, 200, 0),
                                   callback=self.use_item, callback_args=(item,))
                self.buttons.append(use_button)
                
                y_offset += 80
        
        # 返回按钮
        back_button = Button(SCREEN_WIDTH // 2 - 75, y_offset + 20, 150, 40, '返回', GRAY, DARK_GRAY,
                             callback=lambda: setattr(self, 'state', GameState.PLAYING))
        self.buttons.append(back_button)
        
        # 返回主页按钮
        home_button = Button(650, y_offset + 20, 120, 40, '返回主页', GRAY, DARK_GRAY,
                            callback=self.go_to_main_menu)
        self.buttons.append(home_button)
        
        for button in self.buttons:
            button.draw(self.screen)
        
        # 消息
        if self.message:
            message_text = FONT_MEDIUM.render(self.message, True, GREEN)
            message_rect = message_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset + 100))
            self.screen.blit(message_text, message_rect)
    
    def draw_exploring(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 状态栏
        self.draw_status_bar()
        
        # 探索标题
        title_text = FONT_LARGE.render('探索物资', True, DARK_BLUE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title_text, title_rect)
        
        # 探索文本
        if self.explore_result:
            result_text = FONT_MEDIUM.render(self.explore_result, True, BLACK)
            result_rect = result_text.get_rect(center=(SCREEN_WIDTH // 2, 250))
            self.screen.blit(result_text, result_rect)
        else:
            searching_text = FONT_MEDIUM.render('正在搜索物资...', True, BLACK)
            searching_rect = searching_text.get_rect(center=(SCREEN_WIDTH // 2, 250))
            self.screen.blit(searching_text, searching_rect)
        
        # 按钮
        self.buttons = []
        
        if self.explore_result:
            continue_button = Button(SCREEN_WIDTH // 2 - 100, 350, 200, 50, '继续', GRAY, DARK_GRAY,
                                    callback=self.check_for_event)
            self.buttons.append(continue_button)
        else:
            search_button = Button(SCREEN_WIDTH // 2 - 100, 350, 200, 50, '开始搜索', GREEN, (0, 200, 0),
                                  callback=self.perform_explore)
            self.buttons.append(search_button)
        
        back_button = Button(SCREEN_WIDTH // 2 - 100, 420, 200, 50, '返回', GRAY, DARK_GRAY,
                            callback=lambda: (setattr(self, 'state', GameState.PLAYING), 
                                            setattr(self, 'explore_result', '')))
        self.buttons.append(back_button)
        
        # 返回主页按钮
        home_button = Button(650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY,
                            callback=self.go_to_main_menu)
        self.buttons.append(home_button)
        
        for button in self.buttons:
            button.draw(self.screen)
    
    def draw_event(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 状态栏
        self.draw_status_bar()
        
        # 奇遇标题
        title_text = FONT_LARGE.render('奇遇事件', True, DARK_BLUE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title_text, title_rect)
        
        # 事件名称
        if self.event_data:
            name_text = FONT_MEDIUM.render(self.event_data['event_name'], True, BLACK)
            name_rect = name_text.get_rect(center=(SCREEN_WIDTH // 2, 220))
            self.screen.blit(name_text, name_rect)
            
            # 事件描述
            desc_text = FONT_SMALL.render(self.event_data['description'], True, DARK_GRAY)
            desc_rect = desc_text.get_rect(center=(SCREEN_WIDTH // 2, 270))
            self.screen.blit(desc_text, desc_rect)
            
            # 奖励
            reward_text = FONT_MEDIUM.render(f'获得奖励: {self.message}', True, GREEN)
            reward_rect = reward_text.get_rect(center=(SCREEN_WIDTH // 2, 330))
            self.screen.blit(reward_text, reward_rect)
        
        # 按钮
        self.buttons = []
        continue_button = Button(SCREEN_WIDTH // 2 - 100, 400, 200, 50, '继续', GRAY, DARK_GRAY,
                                callback=lambda: (setattr(self, 'state', GameState.PLAYING),
                                                setattr(self, 'event_data', None)))
        self.buttons.append(continue_button)
        
        # 返回主页按钮
        home_button = Button(650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY,
                            callback=self.go_to_main_menu)
        self.buttons.append(home_button)
        
        for button in self.buttons:
            button.draw(self.screen)
    
    def draw_daily_settlement(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 标题
        title_text = FONT_LARGE.render('每日结算', True, DARK_BLUE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title_text, title_rect)
        
        player_state = self.db.get_player_state()
        
        if player_state:
            # 结算信息
            y_offset = 180
            
            # 饱食度消耗
            hunger_loss = 15
            hunger_text = FONT_MEDIUM.render(f'饱食度消耗: -{hunger_loss} (每日基础消耗)', True, BLACK)
            hunger_rect = hunger_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
            self.screen.blit(hunger_text, hunger_rect)
            
            y_offset += 50
            
            # 寒冷伤害
            cold_damage = 0
            if player_state['firewood'] > 0:
                firewood_text = FONT_MEDIUM.render('使用木柴生火，抵御寒冷', True, GREEN)
                firewood_rect = firewood_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
                self.screen.blit(firewood_text, firewood_rect)
            else:
                cold_damage = 20
                cold_text = FONT_MEDIUM.render(f'没有木柴生火，受到寒冷伤害: -{cold_damage}', True, RED)
                cold_rect = cold_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
                self.screen.blit(cold_text, cold_rect)
            
            y_offset += 50
            
            # 饥饿伤害
            hunger_damage = 0
            if player_state['hunger'] <= 0:
                hunger_damage = 15
                damage_text = FONT_MEDIUM.render(f'饱食度为0，受到饥饿伤害: -{hunger_damage}', True, RED)
                damage_rect = damage_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
                self.screen.blit(damage_text, damage_rect)
            
            y_offset += 80
            
            # 当前状态
            state_text = FONT_MEDIUM.render(f'当前状态 - 生命值: {player_state["health"]}, 饱食度: {player_state["hunger"]}', True, BLACK)
            state_rect = state_text.get_rect(center=(SCREEN_WIDTH // 2, y_offset))
            self.screen.blit(state_text, state_rect)
        
        # 按钮
        self.buttons = []
        next_day_button = Button(SCREEN_WIDTH // 2 - 100, y_offset + 80, 200, 50, '开始新的一天', GREEN, (0, 200, 0),
                                 callback=self.next_day)
        self.buttons.append(next_day_button)
        
        # 返回主页按钮
        home_button = Button(650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY,
                            callback=self.go_to_main_menu)
        self.buttons.append(home_button)
        
        for button in self.buttons:
            button.draw(self.screen)
    
    def draw_game_over(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 标题
        title_text = FONT_LARGE.render('游戏结束', True, RED)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(title_text, title_rect)
        
        player_state = self.db.get_player_state()
        
        if player_state:
            day_text = FONT_MEDIUM.render(f'你在第 {player_state["day"]} 天死去了', True, BLACK)
            day_rect = day_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(day_text, day_rect)
        
        # 按钮
        self.buttons = []
        restart_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 80, 200, 50, '重新开始', GREEN, (0, 200, 0),
                               callback=lambda: (self.reset_game(), setattr(self, 'state', GameState.PLAYING)))
        quit_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 150, 200, 50, '退出游戏', RED, (200, 0, 0),
                            callback=lambda: (pygame.quit(), sys.exit()))
        self.buttons.extend([restart_button, quit_button])
        
        for button in self.buttons:
            button.draw(self.screen)
    
    def draw_victory(self):
        self.screen.fill(LIGHT_BLUE)
        
        # 标题
        title_text = FONT_LARGE.render('恭喜！你成功生存了100天！', True, GREEN)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(title_text, title_rect)
        
        # 庆祝文本
        congrats_text = FONT_MEDIUM.render('你成功度过了这个严酷的寒冬！', True, BLACK)
        congrats_rect = congrats_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(congrats_text, congrats_rect)
        
        # 按钮
        self.buttons = []
        restart_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 80, 200, 50, '重新开始', GREEN, (0, 200, 0),
                               callback=lambda: (self.reset_game(), setattr(self, 'state', GameState.PLAYING)))
        quit_button = Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 150, 200, 50, '退出游戏', RED, (200, 0, 0),
                            callback=lambda: (pygame.quit(), sys.exit()))
        self.buttons.extend([restart_button, quit_button])
        
        for button in self.buttons:
            button.draw(self.screen)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            # 键盘事件
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.PLAYING:
                    # 方向键选择选项
                    if self.dialogue_options:
                        options_count = len(self.dialogue_options)
                        if event.key == pygame.K_UP:
                            self.selected_option = (self.selected_option - 1) % options_count
                        elif event.key == pygame.K_DOWN:
                            self.selected_option = (self.selected_option + 1) % options_count
                    
                    # 回车或空格确认
                    if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        self.handle_dialogue_selection()
            
            # 鼠标点击事件
            if event.type == pygame.MOUSEBUTTONDOWN:
                # 处理所有按钮点击
                for button in self.buttons:
                    button.is_clicked(event)
                
                # 游戏界面中的选项也可以点击
                if self.state == GameState.PLAYING and self.dialogue_options:
                    options_list = list(self.dialogue_options.keys())
                    y_offset = 350
                    mouse_pos = pygame.mouse.get_pos()
                    
                    for i, option in enumerate(options_list):
                        option_rect = pygame.Rect(30, y_offset, SCREEN_WIDTH - 80, 40)
                        if option_rect.collidepoint(mouse_pos):
                            self.selected_option = i
                            self.handle_dialogue_selection()
                            break
                        y_offset += 50
    
    def handle_dialogue_selection(self):
        if not self.dialogue_options:
            # 没有选项，继续下一段对话
            dialogue = self.db.get_dialogue(self.current_day, self.current_dialogue_order)
            if dialogue and dialogue['next_dialogue']:
                self.current_dialogue_order = dialogue['next_dialogue']
                self.load_dialogue()
            return
        
        options_list = list(self.dialogue_options.keys())
        if self.selected_option < len(options_list):
            selected_action = self.dialogue_options[options_list[self.selected_option]]
            
            if selected_action == 'next_day':
                self.end_day()
            elif selected_action == 'explore':
                self.state = GameState.EXPLORING
                self.buttons = []
            elif selected_action == 'shop':
                self.state = GameState.SHOP
                self.buttons = []
            elif selected_action == 'use_item':
                self.state = GameState.INVENTORY
                self.buttons = []
    
    def buy_item(self, item):
        player_state = self.db.get_player_state()
        if player_state['coins'] >= item['price']:
            # 扣除金币
            self.db.update_player_state(coins=player_state['coins'] - item['price'])
            
            # 添加到库存
            self.db.add_to_inventory(item['item_name'])
            
            self.show_message(f'购买了 {item["item_name"]}！')
        else:
            self.show_message('金币不足！')
    
    def use_item(self, item):
        # 解析效果
        effect_parts = item['effect'].split(':')
        effect_type = effect_parts[0]
        effect_value = int(effect_parts[1])
        
        player_state = self.db.get_player_state()
        
        if effect_type == 'hunger':
            new_hunger = min(100, player_state['hunger'] + effect_value)
            self.db.update_player_state(hunger=new_hunger)
            self.show_message(f'使用了 {item["item_name"]}，饱食度 +{effect_value}')
        elif effect_type == 'health':
            new_health = min(100, player_state['health'] + effect_value)
            self.db.update_player_state(health=new_health)
            self.show_message(f'使用了 {item["item_name"]}，生命值 +{effect_value}')
        elif effect_type == 'firewood':
            new_firewood = player_state['firewood'] + effect_value
            self.db.update_player_state(firewood=new_firewood)
            self.show_message(f'添加了 {effect_value} 捆木柴')
        
        # 从库存移除
        self.db.remove_from_inventory(item['item_name'])
    
    def perform_explore(self):
        # 随机获得金币
        coins_found = random.randint(1, 8)
        player_state = self.db.get_player_state()
        self.db.update_player_state(coins=player_state['coins'] + coins_found)
        
        # 随机找到物品
        found_items = []
        if random.random() < 0.3:
            item = random.choice(['面包', '矿泉水'])
            self.db.add_to_inventory(item)
            found_items.append(item)
        
        result_parts = [f'找到了 {coins_found} 枚金币！']
        if found_items:
            result_parts.append(f'还找到了: {", ".join(found_items)}')
        
        self.explore_result = ' '.join(result_parts)
    
    def check_for_event(self):
        # 30%概率触发奇遇
        if random.random() < 0.3:
            event = self.db.get_random_event()
            if event:
                self.event_data = event
                self.give_event_reward(event['reward'])
                self.state = GameState.EVENT
                return
        
        # 没有奇遇，返回游戏
        self.state = GameState.PLAYING
        self.explore_result = ''
        self.buttons = []
    
    def give_event_reward(self, reward_str):
        rewards = reward_str.split(',')
        reward_messages = []
        
        for reward in rewards:
            reward_parts = reward.split(':')
            reward_type = reward_parts[0]
            reward_value = reward_parts[1]
            
            if reward_type == 'coins':
                coins = int(reward_value)
                player_state = self.db.get_player_state()
                self.db.update_player_state(coins=player_state['coins'] + coins)
                reward_messages.append(f'{coins} 金币')
            elif reward_type == 'item':
                item_name = reward_value
                self.db.add_to_inventory(item_name)
                reward_messages.append(f'{item_name}')
        
        self.show_message(', '.join(reward_messages))
    
    def end_day(self):
        # 每日结算
        player_state = self.db.get_player_state()
        
        # 饱食度消耗
        new_hunger = max(0, player_state['hunger'] - 15)
        
        # 寒冷伤害
        cold_damage = 0
        if player_state['firewood'] > 0:
            # 使用木柴
            self.db.update_player_state(firewood=player_state['firewood'] - 1)
        else:
            cold_damage = 20
        
        # 饥饿伤害
        hunger_damage = 0
        if new_hunger <= 0:
            hunger_damage = 15
        
        # 计算新生命值
        new_health = max(0, player_state['health'] - cold_damage - hunger_damage)
        
        # 更新状态
        self.db.update_player_state(
            hunger=new_hunger,
            health=new_health
        )
        
        # 检查游戏状态
        if new_health <= 0:
            self.db.update_player_state(is_alive=0)
            self.state = GameState.GAME_OVER
        else:
            self.state = GameState.DAILY_SETTLEMENT
        
        self.buttons = []
    
    def next_day(self):
        player_state = self.db.get_player_state()
        
        # 检查是否胜利
        if player_state['day'] >= 100:
            self.state = GameState.VICTORY
            return
        
        # 新的一天
        new_day = player_state['day'] + 1
        self.db.update_player_state(day=new_day)
        self.current_day = new_day
        self.current_dialogue_order = 1
        self.load_dialogue()
        
        self.state = GameState.PLAYING
        self.buttons = []
    
    def draw(self):
        if self.state == GameState.MAIN_MENU:
            self.draw_main_menu()
        elif self.state == GameState.PLAYING:
            self.draw_playing()
        elif self.state == GameState.SHOP:
            self.draw_shop()
        elif self.state == GameState.INVENTORY:
            self.draw_inventory()
        elif self.state == GameState.EXPLORING:
            self.draw_exploring()
        elif self.state == GameState.EVENT:
            self.draw_event()
        elif self.state == GameState.DAILY_SETTLEMENT:
            self.draw_daily_settlement()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.state == GameState.VICTORY:
            self.draw_victory()
        
        pygame.display.flip()
    
    def run(self):
        while True:
            self.update()
            self.handle_events()
            self.draw()
            self.clock.tick(FPS)


if __name__ == '__main__':
    game = Game()
    game.run()
