import math

# --- 宏观配置参数 ---
MAP_SIZE = 8
GLOBAL_MAX_CAPACITY = 11748 
INJECTION_INTERVAL_HOURS = 24  # 游戏时间每24小时注入一次

# --- 时间流速配置 ---
# 规则: 现实3秒 = 游戏1分钟
# 现实 72分钟(4320秒) = 游戏 1天(1440分钟)
# -> 1 游戏小时 = 60 游戏分钟 = 180 现实秒
REAL_SECONDS_PER_GAME_HOUR = 180.0

# 区块配置
BLOCK_CONFIG = {
    'City':  {'cap': 625, 'name': '城市', 'type': 'City'},
    'Town':  {'cap': 324, 'name': '城镇', 'type': 'Town'},
    'Hwy':   {'cap': 484, 'name': '高速', 'type': 'Hwy'},
    'Rural': {'cap': 144, 'name': '乡村', 'type': 'Rural'},
    'Sub':   {'cap': 64,  'name': '郊区', 'type': 'Sub'},
    'Lake':  {'cap': 0,   'name': '湖泊', 'type': 'Lake'}
}

class MacroBlock:
    """宏观区块对象"""
    def __init__(self, r, c, b_type):
        self.r = r
        self.c = c
        self.b_type = b_type
        self.cfg = BLOCK_CONFIG[b_type]
        self.max_cap = self.cfg['cap']
        self.name = self.cfg['name']
        
        # 动态数据
        self.current_zombies = self.max_cap if b_type != 'Lake' else 0
        self.food_kg = 0.0
        self.wealth_mult = 1.0
        self.last_push_hour = -999 # 上次执行溢出迁移的游戏小时数

    def update_wealth(self):
        """根据食物重量更新财富倍率"""
        if self.food_kg < 10: self.wealth_mult = 1.0
        elif self.food_kg < 30: self.wealth_mult = 1.1
        elif self.food_kg < 50: self.wealth_mult = 1.2
        elif self.food_kg < 200: self.wealth_mult = 1.4
        else: self.wealth_mult = 1.8

    def get_fill_rate(self):
        if self.max_cap == 0: return 0
        return self.current_zombies / self.max_cap

    def to_dict(self):
        """输出给前端/微观系统的快照"""
        return {
            "coords": (self.r, self.c),
            "type": self.b_type,
            "name": self.name,
            "zombies": int(self.current_zombies),
            "max_cap": self.max_cap,
            "fill_rate": round(self.get_fill_rate(), 2),
            "wealth_mult": self.wealth_mult,
            "food_kg": self.food_kg
        }

class MacroMapLogic:
    def __init__(self):
        self.grid = [[None for _ in range(MAP_SIZE)] for _ in range(MAP_SIZE)]
        
        # 时间系统
        self.total_game_hours = 0
        self.time_accumulator = 0.0 # 用于累积现实时间
        
        # 状态数据
        self.total_zombies = 0
        self.active_flows = []     # 当前小时发生的流动事件
        self.last_event_msg = "Macro System Initialized"
        
        # 初始化地图
        self._generate_map_layout()

    def _generate_map_layout(self):
        """生成特定的十字风车/不对称湖泊布局"""
        # 矩阵字符映射
        # S=Sub, R=Rural, L=Lake, H=Hwy, T=Town, C=City
        layout_codes = [
            ['S', 'S', 'S', 'H', 'S', 'L', 'R', 'S'],
            ['L', 'L', 'S', 'H', 'S', 'S', 'S', 'S'],
            ['L', 'S', 'S', 'T', 'T', 'R', 'S', 'S'],
            ['H', 'H', 'T', 'C', 'C', 'T', 'S', 'S'],
            ['S', 'R', 'T', 'C', 'C', 'T', 'H', 'H'],
            ['S', 'L', 'R', 'T', 'T', 'S', 'S', 'R'],
            ['S', 'L', 'L', 'R', 'H', 'S', 'R', 'S'], 
            ['S', 'S', 'S', 'S', 'H', 'S', 'L', 'S']
        ]

        char_map = {
            'S': 'Sub', 'R': 'Rural', 'L': 'Lake', 
            'H': 'Hwy', 'T': 'Town', 'C': 'City'
        }

        for r in range(MAP_SIZE):
            for c in range(MAP_SIZE):
                code = layout_codes[r][c]
                self.grid[r][c] = MacroBlock(r, c, char_map[code])
        
        self._recalc_total()

    def _recalc_total(self):
        self.total_zombies = int(sum(b.current_zombies for row in self.grid for b in row))

    # ==========================================
    # 核心输入接口 (Inputs)
    # ==========================================

    def update(self, delta_real_seconds):
        """
        [主循环入口]
        在你的游戏主循环中调用，传入上一帧的现实时间间隔。
        如果累积时间超过1个游戏小时，触发一次逻辑计算。
        :return: bool (本帧是否触发了小时更新)
        """
        self.time_accumulator += delta_real_seconds
        
        if self.time_accumulator >= REAL_SECONDS_PER_GAME_HOUR:
            # 消耗时间池，推进游戏小时
            while self.time_accumulator >= REAL_SECONDS_PER_GAME_HOUR:
                self.time_accumulator -= REAL_SECONDS_PER_GAME_HOUR
                self._process_game_hour()
            return True # 发生了更新
            
        return False # 无更新

    def interact(self, r, c, action_type, value):
        """
        [微观地图交互接口]
        当玩家在微观地图做了什么，通过此接口同步到宏观数据。
        :param action_type: 'kill' (击杀丧尸) | 'feed' (放置食物/噪音)
        :param value: 数量
        """
        if not (0 <= r < MAP_SIZE and 0 <= c < MAP_SIZE): return
        
        blk = self.grid[r][c]
        
        if action_type == 'kill':
            # 击杀逻辑：不能减到负数
            actual_kill = min(blk.current_zombies, value)
            blk.current_zombies -= actual_kill
            self.last_event_msg = f"Zone({r},{c}) Kill: {actual_kill}"
            
        elif action_type == 'feed' and blk.b_type != 'Lake':
            # 投食逻辑：增加财富值，更新倍率
            blk.food_kg += value
            blk.update_wealth()
            self.last_event_msg = f"Zone({r},{c}) Feed: +{value}kg"
            
        self._recalc_total()

    # ==========================================
    # 核心输出接口 (Outputs)
    # ==========================================

    def get_map_snapshot(self):
        """获取全图数据快照 (用于渲染或存档)"""
        return [[b.to_dict() for b in row] for row in self.grid]

    def get_flow_events(self):
        """获取最近一小时发生的流动事件 (用于画箭头)"""
        return self.active_flows

    def get_game_time(self):
        """获取当前游戏时间"""
        day = self.total_game_hours // 24
        hour = self.total_game_hours % 24
        return {"day": day, "hour": hour, "total_hours": self.total_game_hours}

    # ==========================================
    # 内部逻辑 (Private Logic)
    # ==========================================

    def _process_game_hour(self):
        """执行1个游戏小时的逻辑运算"""
        self.total_game_hours += 1
        self.active_flows.clear()
        changes = [[0.0 for _ in range(MAP_SIZE)] for _ in range(MAP_SIZE)]
        
        # 1. 外部注入 (只在特定的高速路口)
        if self.total_game_hours % INJECTION_INTERVAL_HOURS == 0:
            self._logic_injection()
        
        # 2. 内部迁徙
        for r in range(MAP_SIZE):
            for c in range(MAP_SIZE):
                self._logic_migration_single_block(r, c, changes)
        
        # 3. 应用变化
        for r in range(MAP_SIZE):
            for c in range(MAP_SIZE):
                self.grid[r][c].current_zombies += changes[r][c]
                if self.grid[r][c].current_zombies < 0:
                    self.grid[r][c].current_zombies = 0
        
        self._recalc_total()

    def _logic_injection(self):
        day = self.total_game_hours // 24
        gap = GLOBAL_MAX_CAPACITY - self.total_zombies
        if gap <= 0: return

        # 衰减系数: 天数越久，注入越少
        factor = max(0, 1 - (day / 500.0))
        injection_amount = int(gap * factor)
        if injection_amount <= 0: return

        # 定义具体的4个高速入口坐标
        entry_coords = [(0, 3), (7, 4), (3, 0), (4, 7)]
        valid_entries = [self.grid[r][c] for r, c in entry_coords]

        per_block = injection_amount // len(valid_entries)
        
        for blk in valid_entries:
            blk.current_zombies += per_block
            
            # 计算虚拟起点用于可视化
            dr, dc = 0, 0
            if blk.r == 0: dr = 1
            elif blk.r == 7: dr = -1
            if blk.c == 0: dc = 1
            elif blk.c == 7: dc = -1
            
            self.active_flows.append({
                'start': (blk.r - dr, blk.c - dc),
                'end': (blk.r, blk.c),
                'amount': per_block,
                'type': 'injection'
            })
        
        self.last_event_msg = f"Day {day}: Injected {injection_amount} Zs"

    def _logic_migration_single_block(self, r, c, changes):
        curr = self.grid[r][c]
        if curr.b_type == 'Lake': return

        neighbors = []
        for nr, nc in [(r-1, c), (r+1, c), (r, c-1), (r, c+1)]:
            if 0 <= nr < MAP_SIZE and 0 <= nc < MAP_SIZE:
                if self.grid[nr][nc].b_type != 'Lake':
                    neighbors.append((nr, nc))

        # 逻辑 A: 溢出 (Push) -> 白色箭头
        if curr.current_zombies > curr.max_cap:
            excess = curr.current_zombies - curr.max_cap
            if neighbors:
                flow_per = math.floor(excess / len(neighbors))
                if flow_per >= 1:
                    total_flow = flow_per * len(neighbors)
                    # 动态频率控制
                    interval = 3 if total_flow >= 12 else 12
                    
                    if self.total_game_hours - curr.last_push_hour >= interval:
                        curr.last_push_hour = self.total_game_hours
                        changes[r][c] -= total_flow
                        for nr, nc in neighbors:
                            changes[nr][nc] += flow_per
                            self.active_flows.append({
                                'start': (r, c), 'end': (nr, nc),
                                'amount': flow_per, 'type': 'push'
                            })

        # 逻辑 B: 吸引 (Pull) -> 蓝色箭头
        threshold = 0.5 * curr.wealth_mult
        if curr.get_fill_rate() < threshold:
            for nr, nc in neighbors:
                source = self.grid[nr][nc]
                source_limit = source.max_cap * 0.30
                if source.current_zombies > source_limit:
                    pull_amt = math.floor(source.current_zombies * 0.1 * curr.wealth_mult)
                    max_pull = int(source.current_zombies - source_limit)
                    pull_amt = min(pull_amt, max_pull)
                    
                    if pull_amt > 0:
                        changes[r][c] += pull_amt
                        changes[nr][nc] -= pull_amt
                        self.active_flows.append({
                            'start': (nr, nc), 'end': (r, c),
                            'amount': pull_amt, 'type': 'pull'
                        })
