import pygame
import sqlite3
import random
import sys
import os
import traceback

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
        'C:/Windows/Fonts/msyh.ttc',
        'C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/simsun.ttc',
        'C:/Windows/Fonts/msyhbd.ttc',
        'C:/Windows/Fonts/simkai.ttf',
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return pygame.font.Font(font_path, size)
            except Exception as e:
                print(f"无法加载字体 {font_path}: {e}")
                continue
    
    try:
        return pygame.font.SysFont('simsun,nsimsun,microsoft yahei', size)
    except:
        return pygame.font.Font(None, size)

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
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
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
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT UNIQUE,
                    quantity INTEGER DEFAULT 0,
                    description TEXT,
                    effect TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS shop_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT UNIQUE,
                    price INTEGER,
                    description TEXT,
                    effect TEXT
                )
            ''')
            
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
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_name TEXT UNIQUE,
                    description TEXT,
                    reward TEXT,
                    probability REAL
                )
            ''')
            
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
            
            dialogues_data = [
                (1, 1, '旁白', '这是一个寒冷的冬天，暴风雪已经持续了好几天。你独自一人在这片荒凉的土地上，必须想办法生存100天。', None, 2),
                (1, 2, '旁白', '你的背包里只有少量的补给：一块面包、一瓶水和一些木柴。', None, 3),
                (1, 3, '旁白', '你需要找到更多的物资，保持温暖，才能在这个严酷的冬天生存下去。', '{"开始新的一天": "next_day"}', None),
                (2, 1, '旁白', '第二天的清晨，阳光微弱地透过云层。你感到饥饿和寒冷。', None, 2),
                (2, 2, '旁白', '远处似乎有一些废弃的建筑，也许那里有一些有用的物资。', None, 3),
                (2, 3, '旁白', '你决定先做什么？', '{"去探索": "explore", "去商店看看": "shop", "使用物品": "use_item"}', None),
                (0, 1, '旁白', '新的一天开始了。寒冷的空气让你瑟瑟发抖。', None, 2),
                (0, 2, '旁白', '你需要今天找到足够的食物和燃料，否则很难熬过这个冬天。', '{"探索物资": "explore", "访问商店": "shop", "使用物品": "use_item"}', None)
            ]
            
            cursor.executemany('''
                INSERT OR IGNORE INTO dialogues (day, dialogue_order, speaker, text, options, next_dialogue)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', dialogues_data)
            
            cursor.execute('SELECT COUNT(*) FROM player_state')
            if cursor.fetchone()[0] == 0:
                cursor.execute('''
                    INSERT INTO player_state (day, health, hunger, coins, firewood, is_alive)
                    VALUES (1, 100, 100, 10, 1, 1)
                ''')
                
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
        except Exception as e:
            print(f"数据库初始化错误: {e}")
            traceback.print_exc()
    
    def get_player_state(self):
        try:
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
        except Exception as e:
            print(f"获取玩家状态错误: {e}")
        return None
    
    def update_player_state(self, **kwargs):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            set_clauses = []
            values = []
            
            for key, value in kwargs.items():
                set_clauses.append(f'{key} = ?')
                values.append(value)
            
            values.append(1)
            
            cursor.execute(f'''
                UPDATE player_state SET {', '.join(set_clauses)} WHERE id = ?
            ''', values)
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"更新玩家状态错误: {e}")
            traceback.print_exc()
    
    def get_inventory(self):
        try:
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
        except Exception as e:
            print(f"获取库存错误: {e}")
        return []
    
    def add_to_inventory(self, item_name, quantity=1):
        try:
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
        except Exception as e:
            print(f"添加到库存错误: {e}")
    
    def remove_from_inventory(self, item_name, quantity=1):
        try:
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
        except Exception as e:
            print(f"从库存移除错误: {e}")
        return False
    
    def get_shop_items(self):
        try:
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
        except Exception as e:
            print(f"获取商店物品错误: {e}")
        return []
    
    def get_dialogue(self, day, dialogue_order):
        try:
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
        except Exception as e:
            print(f"获取对话错误: {e}")
        return None
    
    def get_random_event(self):
        try:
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
            
            if not event_list:
                return None
            
            rand_num = random.random()
            cumulative = 0
            for event in event_list:
                cumulative += event['probability']
                if rand_num <= cumulative:
                    return event
            
            return random.choice(event_list)
        except Exception as e:
            print(f"获取随机事件错误: {e}")
        return None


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


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption('寒冬生存100天')
        self.clock = pygame.time.Clock()
        
        self.state = GameState.MAIN_MENU
        self.current_day = 1
        self.current_dialogue_order = 1
        self.dialogue_text = ''
        self.dialogue_options = {}
        self.selected_option = 0
        
        self.message = ''
        self.message_timer = 0
        
        self.explore_result = ''
        self.event_data = None
        
        self.hovered_option = -1
        
        self.init_game()
    
    def init_game(self):
        try:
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
        except Exception as e:
            print(f"游戏初始化错误: {e}")
            traceback.print_exc()
    
    def reset_game(self):
        self.init_game()
    
    def load_dialogue(self):
        try:
            dialogue = self.db.get_dialogue(self.current_day, self.current_dialogue_order)
            if dialogue:
                self.dialogue_text = dialogue['text']
                if dialogue['options']:
                    import json
                    self.dialogue_options = json.loads(dialogue['options'])
                else:
                    self.dialogue_options = {}
                self.selected_option = 0
        except Exception as e:
            print(f"加载对话错误: {e}")
            self.dialogue_options = {}
    
    def show_message(self, message):
        self.message = message
        self.message_timer = 180
    
    def update(self):
        if self.message_timer > 0:
            self.message_timer -= 1
            if self.message_timer == 0:
                self.message = ''
    
    def draw_text(self, text, x, y, font, color=BLACK, center=False):
        try:
            text_surface = font.render(text, True, color)
            if center:
                text_rect = text_surface.get_rect(center=(x, y))
                self.screen.blit(text_surface, text_rect)
            else:
                self.screen.blit(text_surface, (x, y))
            return text_surface.get_rect()
        except Exception as e:
            print(f"绘制文本错误: {e}")
            return pygame.Rect(0, 0, 0, 0)
    
    def draw_button(self, x, y, width, height, text, color=GRAY, hover_color=DARK_GRAY, text_color=BLACK):
        mouse_pos = pygame.mouse.get_pos()
        button_rect = pygame.Rect(x, y, width, height)
        
        is_hovered = button_rect.collidepoint(mouse_pos)
        current_color = hover_color if is_hovered else color
        
        pygame.draw.rect(self.screen, current_color, button_rect)
        pygame.draw.rect(self.screen, BLACK, button_rect, 2)
        
        self.draw_text(text, x + width // 2, y + height // 2, FONT_MEDIUM, text_color, center=True)
        
        return is_hovered, button_rect
    
    def draw_main_menu(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            
            self.draw_text('寒冬生存100天', SCREEN_WIDTH // 2, SCREEN_HEIGHT // 4, FONT_LARGE, DARK_BLUE, center=True)
            self.draw_text('在严酷的寒冬中生存', SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, FONT_MEDIUM, DARK_BLUE, center=True)
            
            start_hovered, self.start_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2, 200, 50, 
                '开始游戏', GREEN, (0, 200, 0)
            )
            
            quit_hovered, self.quit_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 70, 200, 50,
                '退出游戏', RED, (200, 0, 0)
            )
        except Exception as e:
            print(f"绘制主菜单错误: {e}")
            traceback.print_exc()
    
    def draw_playing(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            
            self.draw_status_bar()
            self.draw_dialogue_box()
            
            if self.message:
                self.draw_text(self.message, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100, FONT_MEDIUM, RED, center=True)
            
            home_hovered, self.home_button = self.draw_button(
                650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY
            )
        except Exception as e:
            print(f"绘制游戏界面错误: {e}")
            traceback.print_exc()
    
    def draw_status_bar(self):
        try:
            player_state = self.db.get_player_state()
            if not player_state:
                return
            
            status_rect = pygame.Rect(10, 10, SCREEN_WIDTH - 20, 120)
            pygame.draw.rect(self.screen, GRAY, status_rect)
            pygame.draw.rect(self.screen, BLACK, status_rect, 2)
            
            self.draw_text(f'第 {player_state["day"]} 天 / 100天', 20, 20, FONT_MEDIUM, BLACK)
            self.draw_text(f'金币: {player_state["coins"]}', 600, 20, FONT_SMALL, BLACK)
            self.draw_text('生命值:', 20, 60, FONT_SMALL, BLACK)
            
            health_bar_rect = pygame.Rect(100, 60, 200, 25)
            pygame.draw.rect(self.screen, BLACK, health_bar_rect, 2)
            health_fill = (player_state['health'] / 100) * 200
            health_fill_rect = pygame.Rect(100, 60, health_fill, 25)
            pygame.draw.rect(self.screen, RED if player_state['health'] < 30 else GREEN, health_fill_rect)
            self.draw_text(f'{player_state["health"]}/100', 220, 62, FONT_SMALL, BLACK)
            
            self.draw_text('饱食度:', 400, 60, FONT_SMALL, BLACK)
            hunger_bar_rect = pygame.Rect(480, 60, 200, 25)
            pygame.draw.rect(self.screen, BLACK, hunger_bar_rect, 2)
            hunger_fill = (player_state['hunger'] / 100) * 200
            hunger_fill_rect = pygame.Rect(480, 60, hunger_fill, 25)
            pygame.draw.rect(self.screen, BROWN if player_state['hunger'] < 30 else (255, 165, 0), hunger_fill_rect)
            self.draw_text(f'{player_state["hunger"]}/100', 600, 62, FONT_SMALL, BLACK)
            
            self.draw_text(f'木柴: {player_state["firewood"]}', 20, 100, FONT_SMALL, BLACK)
        except Exception as e:
            print(f"绘制状态栏错误: {e}")
    
    def draw_dialogue_box(self):
        try:
            dialogue_rect = pygame.Rect(10, 150, SCREEN_WIDTH - 20, 300)
            pygame.draw.rect(self.screen, WHITE, dialogue_rect)
            pygame.draw.rect(self.screen, BLACK, dialogue_rect, 2)
            
            if self.dialogue_text:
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
                    self.draw_text(line, 30, y_offset, FONT_SMALL, BLACK)
                    y_offset += 30
            
            self.option_rects = []
            if self.dialogue_options:
                options_list = list(self.dialogue_options.keys())
                y_offset = 350
                mouse_pos = pygame.mouse.get_pos()
                
                for i, option in enumerate(options_list):
                    option_rect = pygame.Rect(30, y_offset, SCREEN_WIDTH - 80, 40)
                    self.option_rects.append(option_rect)
                    
                    is_hovered = option_rect.collidepoint(mouse_pos)
                    is_selected = i == self.selected_option
                    
                    if is_hovered or is_selected:
                        pygame.draw.rect(self.screen, DARK_GRAY, option_rect)
                    else:
                        pygame.draw.rect(self.screen, GRAY, option_rect)
                    
                    pygame.draw.rect(self.screen, BLACK, option_rect, 2)
                    self.draw_text(option, 40, y_offset + 10, FONT_SMALL, BLACK)
                    
                    y_offset += 50
        except Exception as e:
            print(f"绘制对话框错误: {e}")
    
    def draw_shop(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            self.draw_status_bar()
            
            self.draw_text('商店', SCREEN_WIDTH // 2, 150, FONT_LARGE, DARK_BLUE, center=True)
            
            shop_items = self.db.get_shop_items()
            player_state = self.db.get_player_state()
            
            y_offset = 200
            self.shop_buttons = []
            
            for item in shop_items:
                item_rect = pygame.Rect(50, y_offset, SCREEN_WIDTH - 100, 60)
                pygame.draw.rect(self.screen, WHITE, item_rect)
                pygame.draw.rect(self.screen, BLACK, item_rect, 2)
                
                self.draw_text(item['item_name'], 70, y_offset + 10, FONT_MEDIUM, BLACK)
                self.draw_text(item['description'], 70, y_offset + 35, FONT_SMALL, DARK_GRAY)
                self.draw_text(f'{item["price"]} 金币', 400, y_offset + 15, FONT_MEDIUM, BLUE)
                
                can_buy = player_state['coins'] >= item['price']
                buy_hovered, buy_rect = self.draw_button(
                    550, y_offset + 10, 100, 40, '购买',
                    GREEN if can_buy else GRAY,
                    (0, 200, 0) if can_buy else GRAY
                )
                self.shop_buttons.append((buy_rect, item, can_buy))
                
                y_offset += 80
            
            back_hovered, self.shop_back_button = self.draw_button(
                SCREEN_WIDTH // 2 - 75, y_offset + 20, 150, 40, '返回', GRAY, DARK_GRAY
            )
            
            home_hovered, self.shop_home_button = self.draw_button(
                650, y_offset + 20, 120, 40, '返回主页', GRAY, DARK_GRAY
            )
            
            if self.message:
                msg_color = RED if '不足' in self.message else GREEN
                self.draw_text(self.message, SCREEN_WIDTH // 2, y_offset + 100, FONT_MEDIUM, msg_color, center=True)
        except Exception as e:
            print(f"绘制商店错误: {e}")
            traceback.print_exc()
    
    def draw_inventory(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            self.draw_status_bar()
            
            self.draw_text('背包', SCREEN_WIDTH // 2, 150, FONT_LARGE, DARK_BLUE, center=True)
            
            inventory = self.db.get_inventory()
            
            y_offset = 200
            self.inventory_buttons = []
            
            if not inventory:
                self.draw_text('背包是空的', SCREEN_WIDTH // 2, 300, FONT_MEDIUM, DARK_GRAY, center=True)
            else:
                for item in inventory:
                    item_rect = pygame.Rect(50, y_offset, SCREEN_WIDTH - 100, 60)
                    pygame.draw.rect(self.screen, WHITE, item_rect)
                    pygame.draw.rect(self.screen, BLACK, item_rect, 2)
                    
                    self.draw_text(f"{item['item_name']} x{item['quantity']}", 70, y_offset + 10, FONT_MEDIUM, BLACK)
                    self.draw_text(item['description'], 70, y_offset + 35, FONT_SMALL, DARK_GRAY)
                    
                    use_hovered, use_rect = self.draw_button(
                        550, y_offset + 10, 100, 40, '使用', GREEN, (0, 200, 0)
                    )
                    self.inventory_buttons.append((use_rect, item))
                    
                    y_offset += 80
            
            back_hovered, self.inv_back_button = self.draw_button(
                SCREEN_WIDTH // 2 - 75, y_offset + 20, 150, 40, '返回', GRAY, DARK_GRAY
            )
            
            home_hovered, self.inv_home_button = self.draw_button(
                650, y_offset + 20, 120, 40, '返回主页', GRAY, DARK_GRAY
            )
            
            if self.message:
                self.draw_text(self.message, SCREEN_WIDTH // 2, y_offset + 100, FONT_MEDIUM, GREEN, center=True)
        except Exception as e:
            print(f"绘制背包错误: {e}")
            traceback.print_exc()
    
    def draw_exploring(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            self.draw_status_bar()
            
            self.draw_text('探索物资', SCREEN_WIDTH // 2, 150, FONT_LARGE, DARK_BLUE, center=True)
            
            if self.explore_result:
                self.draw_text(self.explore_result, SCREEN_WIDTH // 2, 250, FONT_MEDIUM, BLACK, center=True)
                
                continue_hovered, self.explore_continue_button = self.draw_button(
                    SCREEN_WIDTH // 2 - 100, 350, 200, 50, '继续', GRAY, DARK_GRAY
                )
            else:
                self.draw_text('正在搜索物资...', SCREEN_WIDTH // 2, 250, FONT_MEDIUM, BLACK, center=True)
                
                search_hovered, self.explore_search_button = self.draw_button(
                    SCREEN_WIDTH // 2 - 100, 350, 200, 50, '开始搜索', GREEN, (0, 200, 0)
                )
            
            back_hovered, self.explore_back_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, 420, 200, 50, '返回', GRAY, DARK_GRAY
            )
            
            home_hovered, self.explore_home_button = self.draw_button(
                650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY
            )
        except Exception as e:
            print(f"绘制探索界面错误: {e}")
            traceback.print_exc()
    
    def draw_event(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            self.draw_status_bar()
            
            self.draw_text('奇遇事件', SCREEN_WIDTH // 2, 150, FONT_LARGE, DARK_BLUE, center=True)
            
            if self.event_data:
                self.draw_text(self.event_data['event_name'], SCREEN_WIDTH // 2, 220, FONT_MEDIUM, BLACK, center=True)
                self.draw_text(self.event_data['description'], SCREEN_WIDTH // 2, 270, FONT_SMALL, DARK_GRAY, center=True)
                self.draw_text(f'获得奖励: {self.message}', SCREEN_WIDTH // 2, 330, FONT_MEDIUM, GREEN, center=True)
            
            continue_hovered, self.event_continue_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, 400, 200, 50, '继续', GRAY, DARK_GRAY
            )
            
            home_hovered, self.event_home_button = self.draw_button(
                650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY
            )
        except Exception as e:
            print(f"绘制事件界面错误: {e}")
            traceback.print_exc()
    
    def draw_daily_settlement(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            
            self.draw_text('每日结算', SCREEN_WIDTH // 2, 100, FONT_LARGE, DARK_BLUE, center=True)
            
            player_state = self.db.get_player_state()
            
            if player_state:
                y_offset = 180
                
                self.draw_text('饱食度消耗: -15 (每日基础消耗)', SCREEN_WIDTH // 2, y_offset, FONT_MEDIUM, BLACK, center=True)
                y_offset += 50
                
                if player_state['firewood'] > 0:
                    self.draw_text('使用木柴生火，抵御寒冷', SCREEN_WIDTH // 2, y_offset, FONT_MEDIUM, GREEN, center=True)
                else:
                    self.draw_text('没有木柴生火，受到寒冷伤害: -20', SCREEN_WIDTH // 2, y_offset, FONT_MEDIUM, RED, center=True)
                y_offset += 50
                
                if player_state['hunger'] <= 0:
                    self.draw_text('饱食度为0，受到饥饿伤害: -15', SCREEN_WIDTH // 2, y_offset, FONT_MEDIUM, RED, center=True)
                y_offset += 80
                
                self.draw_text(f'当前状态 - 生命值: {player_state["health"]}, 饱食度: {player_state["hunger"]}', 
                             SCREEN_WIDTH // 2, y_offset, FONT_MEDIUM, BLACK, center=True)
            
            next_hovered, self.settlement_next_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, y_offset + 80, 200, 50, '开始新的一天', GREEN, (0, 200, 0)
            )
            
            home_hovered, self.settlement_home_button = self.draw_button(
                650, 520, 120, 40, '返回主页', GRAY, DARK_GRAY
            )
        except Exception as e:
            print(f"绘制每日结算错误: {e}")
            traceback.print_exc()
    
    def draw_game_over(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            
            self.draw_text('游戏结束', SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, FONT_LARGE, RED, center=True)
            
            player_state = self.db.get_player_state()
            if player_state:
                self.draw_text(f'你在第 {player_state["day"]} 天死去了', SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, 
                             FONT_MEDIUM, BLACK, center=True)
            
            restart_hovered, self.gameover_restart_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 80, 200, 50, '重新开始', GREEN, (0, 200, 0)
            )
            
            quit_hovered, self.gameover_quit_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 150, 200, 50, '退出游戏', RED, (200, 0, 0)
            )
        except Exception as e:
            print(f"绘制游戏结束错误: {e}")
            traceback.print_exc()
    
    def draw_victory(self):
        try:
            self.screen.fill(LIGHT_BLUE)
            
            self.draw_text('恭喜！你成功生存了100天！', SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, FONT_LARGE, GREEN, center=True)
            self.draw_text('你成功度过了这个严酷的寒冬！', SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, 
                         FONT_MEDIUM, BLACK, center=True)
            
            restart_hovered, self.victory_restart_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 80, 200, 50, '重新开始', GREEN, (0, 200, 0)
            )
            
            quit_hovered, self.victory_quit_button = self.draw_button(
                SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 150, 200, 50, '退出游戏', RED, (200, 0, 0)
            )
        except Exception as e:
            print(f"绘制胜利界面错误: {e}")
            traceback.print_exc()
    
    def handle_click(self, mouse_pos):
        try:
            if self.state == GameState.MAIN_MENU:
                if hasattr(self, 'start_button') and self.start_button.collidepoint(mouse_pos):
                    self.reset_game()
                    self.state = GameState.PLAYING
                elif hasattr(self, 'quit_button') and self.quit_button.collidepoint(mouse_pos):
                    pygame.quit()
                    sys.exit()
            
            elif self.state == GameState.PLAYING:
                if hasattr(self, 'home_button') and self.home_button.collidepoint(mouse_pos):
                    self.state = GameState.MAIN_MENU
                elif hasattr(self, 'option_rects') and self.option_rects:
                    for i, rect in enumerate(self.option_rects):
                        if rect.collidepoint(mouse_pos):
                            self.selected_option = i
                            self.handle_dialogue_selection()
                            break
            
            elif self.state == GameState.SHOP:
                if hasattr(self, 'shop_back_button') and self.shop_back_button.collidepoint(mouse_pos):
                    self.state = GameState.PLAYING
                elif hasattr(self, 'shop_home_button') and self.shop_home_button.collidepoint(mouse_pos):
                    self.state = GameState.MAIN_MENU
                elif hasattr(self, 'shop_buttons'):
                    for buy_rect, item, can_buy in self.shop_buttons:
                        if buy_rect.collidepoint(mouse_pos) and can_buy:
                            self.buy_item(item)
                            break
            
            elif self.state == GameState.INVENTORY:
                if hasattr(self, 'inv_back_button') and self.inv_back_button.collidepoint(mouse_pos):
                    self.state = GameState.PLAYING
                elif hasattr(self, 'inv_home_button') and self.inv_home_button.collidepoint(mouse_pos):
                    self.state = GameState.MAIN_MENU
                elif hasattr(self, 'inventory_buttons'):
                    for use_rect, item in self.inventory_buttons:
                        if use_rect.collidepoint(mouse_pos):
                            self.use_item(item)
                            break
            
            elif self.state == GameState.EXPLORING:
                if hasattr(self, 'explore_back_button') and self.explore_back_button.collidepoint(mouse_pos):
                    self.state = GameState.PLAYING
                    self.explore_result = ''
                elif hasattr(self, 'explore_home_button') and self.explore_home_button.collidepoint(mouse_pos):
                    self.state = GameState.MAIN_MENU
                elif self.explore_result and hasattr(self, 'explore_continue_button') and self.explore_continue_button.collidepoint(mouse_pos):
                    self.check_for_event()
                elif not self.explore_result and hasattr(self, 'explore_search_button') and self.explore_search_button.collidepoint(mouse_pos):
                    self.perform_explore()
            
            elif self.state == GameState.EVENT:
                if hasattr(self, 'event_continue_button') and self.event_continue_button.collidepoint(mouse_pos):
                    self.state = GameState.PLAYING
                    self.event_data = None
                elif hasattr(self, 'event_home_button') and self.event_home_button.collidepoint(mouse_pos):
                    self.state = GameState.MAIN_MENU
            
            elif self.state == GameState.DAILY_SETTLEMENT:
                if hasattr(self, 'settlement_next_button') and self.settlement_next_button.collidepoint(mouse_pos):
                    self.next_day()
                elif hasattr(self, 'settlement_home_button') and self.settlement_home_button.collidepoint(mouse_pos):
                    self.state = GameState.MAIN_MENU
            
            elif self.state == GameState.GAME_OVER:
                if hasattr(self, 'gameover_restart_button') and self.gameover_restart_button.collidepoint(mouse_pos):
                    self.reset_game()
                    self.state = GameState.PLAYING
                elif hasattr(self, 'gameover_quit_button') and self.gameover_quit_button.collidepoint(mouse_pos):
                    pygame.quit()
                    sys.exit()
            
            elif self.state == GameState.VICTORY:
                if hasattr(self, 'victory_restart_button') and self.victory_restart_button.collidepoint(mouse_pos):
                    self.reset_game()
                    self.state = GameState.PLAYING
                elif hasattr(self, 'victory_quit_button') and self.victory_quit_button.collidepoint(mouse_pos):
                    pygame.quit()
                    sys.exit()
        except Exception as e:
            print(f"处理点击错误: {e}")
            traceback.print_exc()
    
    def handle_events(self):
        try:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                if event.type == pygame.KEYDOWN:
                    if self.state == GameState.PLAYING:
                        if self.dialogue_options:
                            options_count = len(self.dialogue_options)
                            if event.key == pygame.K_UP:
                                self.selected_option = (self.selected_option - 1) % options_count
                            elif event.key == pygame.K_DOWN:
                                self.selected_option = (self.selected_option + 1) % options_count
                        
                        if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                            self.handle_dialogue_selection()
                
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self.handle_click(event.pos)
        except Exception as e:
            print(f"处理事件错误: {e}")
            traceback.print_exc()
    
    def handle_dialogue_selection(self):
        try:
            if not self.dialogue_options:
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
                elif selected_action == 'shop':
                    self.state = GameState.SHOP
                elif selected_action == 'use_item':
                    self.state = GameState.INVENTORY
        except Exception as e:
            print(f"处理对话选择错误: {e}")
            traceback.print_exc()
    
    def buy_item(self, item):
        try:
            player_state = self.db.get_player_state()
            if player_state['coins'] >= item['price']:
                self.db.update_player_state(coins=player_state['coins'] - item['price'])
                self.db.add_to_inventory(item['item_name'])
                self.show_message(f'购买了 {item["item_name"]}！')
            else:
                self.show_message('金币不足！')
        except Exception as e:
            print(f"购买物品错误: {e}")
            traceback.print_exc()
    
    def use_item(self, item):
        try:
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
            
            self.db.remove_from_inventory(item['item_name'])
        except Exception as e:
            print(f"使用物品错误: {e}")
            traceback.print_exc()
    
    def perform_explore(self):
        try:
            coins_found = random.randint(1, 8)
            player_state = self.db.get_player_state()
            self.db.update_player_state(coins=player_state['coins'] + coins_found)
            
            found_items = []
            if random.random() < 0.3:
                item = random.choice(['面包', '矿泉水'])
                self.db.add_to_inventory(item)
                found_items.append(item)
            
            result_parts = [f'找到了 {coins_found} 枚金币！']
            if found_items:
                result_parts.append(f'还找到了: {", ".join(found_items)}')
            
            self.explore_result = ' '.join(result_parts)
        except Exception as e:
            print(f"探索错误: {e}")
            traceback.print_exc()
    
    def check_for_event(self):
        try:
            if random.random() < 0.3:
                event = self.db.get_random_event()
                if event:
                    self.event_data = event
                    self.give_event_reward(event['reward'])
                    self.state = GameState.EVENT
                    return
            
            self.state = GameState.PLAYING
            self.explore_result = ''
        except Exception as e:
            print(f"检查事件错误: {e}")
            traceback.print_exc()
    
    def give_event_reward(self, reward_str):
        try:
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
        except Exception as e:
            print(f"给予奖励错误: {e}")
            traceback.print_exc()
    
    def end_day(self):
        try:
            player_state = self.db.get_player_state()
            
            new_hunger = max(0, player_state['hunger'] - 15)
            
            cold_damage = 0
            if player_state['firewood'] > 0:
                self.db.update_player_state(firewood=player_state['firewood'] - 1)
            else:
                cold_damage = 20
            
            hunger_damage = 0
            if new_hunger <= 0:
                hunger_damage = 15
            
            new_health = max(0, player_state['health'] - cold_damage - hunger_damage)
            
            self.db.update_player_state(
                hunger=new_hunger,
                health=new_health
            )
            
            if new_health <= 0:
                self.db.update_player_state(is_alive=0)
                self.state = GameState.GAME_OVER
            else:
                self.state = GameState.DAILY_SETTLEMENT
        except Exception as e:
            print(f"结束白天错误: {e}")
            traceback.print_exc()
    
    def next_day(self):
        try:
            player_state = self.db.get_player_state()
            
            if player_state['day'] >= 100:
                self.state = GameState.VICTORY
                return
            
            new_day = player_state['day'] + 1
            self.db.update_player_state(day=new_day)
            self.current_day = new_day
            self.current_dialogue_order = 1
            self.load_dialogue()
            
            self.state = GameState.PLAYING
        except Exception as e:
            print(f"下一天错误: {e}")
            traceback.print_exc()
    
    def draw(self):
        try:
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
        except Exception as e:
            print(f"绘制错误: {e}")
            traceback.print_exc()
    
    def run(self):
        print("游戏启动中...")
        while True:
            try:
                self.update()
                self.handle_events()
                self.draw()
                self.clock.tick(FPS)
            except Exception as e:
                print(f"游戏主循环错误: {e}")
                traceback.print_exc()
                pygame.quit()
                sys.exit(1)


if __name__ == '__main__':
    try:
        game = Game()
        game.run()
    except Exception as e:
        print(f"致命错误: {e}")
        traceback.print_exc()
        pygame.quit()
        sys.exit(1)
