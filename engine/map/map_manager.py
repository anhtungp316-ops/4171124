import math
# [修复] 使用相对引用
from .macro_map_logic import MacroMapLogic
from .middle_map_controller import MiddleMapController

# ... (其余代码保持不变) ...
SECTOR_SIZE = 1000.0
MICRO_GRID = 0.25

class MapManager:
    def __init__(self):
        self.macro = MacroMapLogic()
        self.middle = MiddleMapController(self.macro)
        
        self.global_x = 3500.0
        self.global_y = 3500.0
        self._check_sector_update(force=True)

    def update(self, dt, input_x, input_y):
        PLAYER_SPEED = 5.0
        self.global_x += input_x * PLAYER_SPEED * dt
        self.global_y += input_y * PLAYER_SPEED * dt
        
        self.global_x = max(0.1, min(7999.9, self.global_x))
        self.global_y = max(0.1, min(7999.9, self.global_y))

        local_x = self.global_x % SECTOR_SIZE
        local_y = self.global_y % SECTOR_SIZE
        
        self._check_sector_update()
        
        entities = self.middle.tick(dt, (local_x, local_y))
        
        return {
            'player_local': (local_x, local_y),
            'global_pos': (self.global_x, self.global_y),
            'sector': self.middle.current_sector,
            'entities': entities,
            # [新增] 传递掉落物数据给 View
            'dropped_items': self.middle.micro.dropped_items 
        }

    def _check_sector_update(self, force=False):
        new_r = int(self.global_y // SECTOR_SIZE)
        new_c = int(self.global_x // SECTOR_SIZE)
        
        current_r, current_c = self.middle.current_sector
        
        if force or (new_r != current_r) or (new_c != current_c):
            print(f"[MapMgr] 跨区检测: ({current_r},{current_c}) -> ({new_r},{new_c})")
            self.middle.load_sector(new_c, new_r)

    def get_render_data(self, screen_width_m, screen_height_m):
        micro = self.middle.micro
        return micro.obstacles
