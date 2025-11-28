import random
from collections import deque
import sys
import os

# --- 导入依赖 ---
try:
    from .macro_map_logic import MacroMapLogic
except ImportError:
    # 兼容直接运行
    from macro_map_logic import MacroMapLogic

try:
    from .micro_map_logic import MicroMapSystem, SECTOR_WIDTH_M
except ImportError:
    from micro_map_logic import MicroMapSystem, SECTOR_WIDTH_M

# [新增] 导入存档控制器
# 尝试从项目根目录导入
try:
    from editsave.micromapsave.micro_save_controller import MicroSaveController
except ImportError:
    # 如果路径不对，尝试动态添加路径
    try:
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
        from editsave.micromapsave.micro_save_controller import MicroSaveController
    except Exception as e:
        print(f"[MiddleMap] Warning: 无法导入存档控制器 ({e})，自动存档将失效。")
        MicroSaveController = None

# --- 配置 ---
MAX_PHYSICS_ZOMBIES = 150   
SPAWN_RATE = 5              

class MiddleMapController:
    """
    中等地图控制器
    职责：管理微观世界的加载、卸载、存档、生物生成
    """
    def __init__(self, macro_system: MacroMapLogic):
        self.macro = macro_system
        self.micro = MicroMapSystem()
        
        self.current_sector = (-1, -1) # (r, c)
        self.macro_population = 0      
        
        self.spawn_queue = deque()
        self.spawn_timer = 0.0
        self._uid_counter = 0

    def load_sector(self, global_x_km, global_y_km):
        """
        切换地图区域 (核心逻辑)
        """
        new_r, new_c = int(global_y_km), int(global_x_km)
        
        # 边界检查
        new_r = max(0, min(7, new_r))
        new_c = max(0, min(7, new_c))
        
        # 如果区域没变，直接返回
        if (new_r, new_c) == self.current_sector:
            return

        print(f"[Middle] 正在切换区块: {self.current_sector} -> ({new_r}, {new_c})")

        # --- [步骤 1] 离开旧区块前，保存旧数据 ---
        if self.current_sector != (-1, -1) and MicroSaveController:
            old_r, old_c = self.current_sector
            # 获取旧区块的类型 (用于存入对应文件夹)
            if 0 <= old_r < 8 and 0 <= old_c < 8:
                old_block = self.macro.grid[old_r][old_c]
                MicroSaveController.save_sector(self.micro, old_r, old_c, old_block.b_type)

        # --- [步骤 2] 更新坐标 ---
        self.current_sector = (new_r, new_c)
        
        # --- [步骤 3] 加载新区块数据 ---
        if MicroSaveController:
            new_block = self.macro.grid[new_r][new_c]
            # load_sector 内部会自动清空旧数据
            MicroSaveController.load_sector(self.micro, new_r, new_c, new_block.b_type)
        else:
            # 无存档系统时的兜底清空
            self.micro.obstacles.clear()
            self.micro.y_axis.height_map.clear()
        
        # --- [步骤 4] 恢复/初始化 游戏逻辑 (僵尸、玩家) ---
        # 1. 重置生成队列
        self.spawn_queue.clear()
        
        # 2. 获取新区块宏观数据
        block = self.macro.grid[new_r][new_c]
        self.macro_population = int(block.current_zombies)
        
        # 3. 确保玩家实体存在
        if not self.micro.player_entity:
            self.micro.spawn_player(500.0, 500.0)
        
        # 4. 重新生成僵尸 (存档系统只存建筑，不存僵尸位置，所以每次都要重刷)
        self.micro.entities.clear() 
        initial_count = min(self.macro_population, MAX_PHYSICS_ZOMBIES)
        for _ in range(initial_count):
            self.spawn_queue.append('random_init')

    def tick(self, dt, player_pos_tuple):
        """主循环接口"""
        # 1. 更新玩家物理位置
        if self.micro.player_entity:
            px, py = player_pos_tuple
            self.micro.player_entity.x = px
            self.micro.player_entity.y = py

        # 2. 驱动宏观逻辑
        if self.macro.update(dt):
            self._sync_macro_events()
            # 更新缓存
            if self.current_sector != (-1, -1):
                blk = self.macro.grid[self.current_sector[0]][self.current_sector[1]]
                self.macro_population = int(blk.current_zombies)

        # 3. 驱动微观物理
        self.micro.update(dt)

        # 4. 管理生成队列
        self._process_spawn_queue(dt, player_pos_tuple)
        self._check_repopulation(player_pos_tuple)

        return self.micro.entities

    def on_zombie_killed(self, uid):
        """玩家击杀僵尸"""
        if uid in self.micro.entities:
            self.micro.despawn_entity(uid)
            if self.current_sector != (-1, -1):
                r, c = self.current_sector
                self.macro.interact(r, c, 'kill', 1)
                self.macro_population = max(0, self.macro_population - 1)
            return True
        return False

    def _sync_macro_events(self):
        """处理尸潮"""
        flows = self.macro.get_flow_events()
        my_pos = self.current_sector
        for flow in flows:
            if flow['end'] == my_pos:
                amount = flow['amount']
                sr, sc = flow['start']
                direction = 'random'
                if sr < my_pos[0]: direction = 'North'
                elif sr > my_pos[0]: direction = 'South'
                elif sc < my_pos[1]: direction = 'West'
                elif sc > my_pos[1]: direction = 'East'
                
                for _ in range(amount):
                    self.spawn_queue.append(direction)

    def _process_spawn_queue(self, dt, player_pos):
        """平滑生成"""
        self.spawn_timer += dt
        if self.spawn_timer < (1.0 / SPAWN_RATE):
            return
        self.spawn_timer = 0

        if not self.spawn_queue: return
        if len(self.micro.entities) >= MAX_PHYSICS_ZOMBIES: return

        task = self.spawn_queue.popleft()
        px, py = player_pos
        spawn_pos = (0, 0)

        if task == 'random_init':
            spawn_pos = (random.uniform(0, SECTOR_WIDTH_M), random.uniform(0, SECTOR_WIDTH_M))
        elif task in ['North', 'South', 'West', 'East']:
            jitter = random.uniform(0, SECTOR_WIDTH_M)
            if task == 'North': spawn_pos = (jitter, SECTOR_WIDTH_M - 1)
            elif task == 'South': spawn_pos = (jitter, 1)
            elif task == 'West': spawn_pos = (1, jitter)
            elif task == 'East': spawn_pos = (SECTOR_WIDTH_M - 1, jitter)
        elif task == 'refill':
            angle = random.uniform(0, 6.28)
            dist = random.uniform(100, 150)
            spawn_pos = (
                px + math.cos(angle) * dist,
                py + math.sin(angle) * dist
            )
            # 钳位在地图内
            spawn_pos = (
                max(1, min(SECTOR_WIDTH_M-1, spawn_pos[0])),
                max(1, min(SECTOR_WIDTH_M-1, spawn_pos[1]))
            )

        self._uid_counter += 1
        self.micro.spawn_zombie(self._uid_counter, spawn_pos[0], spawn_pos[1])

    def _check_repopulation(self, player_pos):
        """自动补员"""
        current_phys_count = len(self.micro.entities)
        if current_phys_count < MAX_PHYSICS_ZOMBIES and current_phys_count < self.macro_population:
            if not self.spawn_queue and random.random() < 0.02:
                self.spawn_queue.append('refill')
