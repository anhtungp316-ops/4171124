import math
import random

try:
    from .y_axis import YAxisSystem
    from zombie.zombie_logic import ZombieLogic
except ImportError:
    try:
        from y_axis import YAxisSystem
        import sys, os
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
        from zombie.zombie_logic import ZombieLogic
    except:
        print("错误: 导入依赖失败")
        raise

MICRO_GRID_SIZE = 0.25 
SECTOR_WIDTH_M = 1000.0 
GRID_DIMENSION = int(SECTOR_WIDTH_M / MICRO_GRID_SIZE)

# [新增] 残肢消失时间 (秒)
LIMB_DESPAWN_TIME = 30.0 

class MicroEntity:
    def __init__(self, uid, x_meter, y_meter, radius=0.3):
        self.uid = uid
        self.x = x_meter
        self.y = y_meter
        self.z = 0.0 
        self.radius = radius 
        self.speed = 0.0
        self.vx = 0.0
        self.vy = 0.0

    @property
    def pos_3d(self):
        return (self.x, self.y, self.z)

# [新增] 掉落的残肢实体
class MicroDroppedLimb(MicroEntity):
    def __init__(self, uid, x, y, bone_name):
        super().__init__(uid, x, y, radius=0.1)
        self.bone_name = bone_name # 记录是哪块骨头 (如 'left_farm')
        self.lifetime = LIMB_DESPAWN_TIME # 剩余寿命
        self.rotation = random.uniform(0, 360) # 掉落时的随机角度

class MicroZombie(MicroEntity):
    def __init__(self, uid, x, y):
        super().__init__(uid, x, y, radius=0.25)
        self.logic = ZombieLogic(uid, x, y, z=0.0)
        self.think_timer = random.uniform(0, 0.2) 

class MicroMapSystem:
    def __init__(self):
        self.y_axis = YAxisSystem()
        self.entities = {} 
        self.player_entity = None
        self.obstacles = {} 
        
        # [新增] 专门存储掉落物 (残肢/物品)
        # 使用 list 方便遍历和删除，或者用 dict {uid: obj}
        self.dropped_items = {}
        self._item_uid_counter = 0

    # ... (place_obstacle, remove_obstacle 保持不变) ...
    def place_obstacle(self, x_meter, y_meter, height=3.0, type_id='wall'):
        self.y_axis.set_obstacle(x_meter, y_meter, height)
        gx = math.floor(x_meter / MICRO_GRID_SIZE)
        gy = math.floor(y_meter / MICRO_GRID_SIZE)
        self.obstacles[(gx, gy)] = type_id

    def remove_obstacle(self, x_meter, y_meter):
        self.y_axis.set_obstacle(x_meter, y_meter, 0.0)
        gx = math.floor(x_meter / MICRO_GRID_SIZE)
        gy = math.floor(y_meter / MICRO_GRID_SIZE)
        if (gx, gy) in self.obstacles:
            del self.obstacles[(gx, gy)]

    # ... (spawn_player, spawn_zombie, despawn_entity 保持不变) ...
    def spawn_player(self, x, y):
        self.player_entity = MicroEntity('player', x, y, radius=0.3)
        return self.player_entity

    def spawn_zombie(self, uid, x, y):
        z = MicroZombie(uid, x, y)
        self.entities[uid] = z
        return z

    def despawn_entity(self, uid):
        if uid in self.entities:
            del self.entities[uid]

    # [新增] 生成掉落残肢
    def spawn_limb(self, x, y, bone_name):
        self._item_uid_counter += 1
        uid = f"limb_{self._item_uid_counter}"
        limb = MicroDroppedLimb(uid, x, y, bone_name)
        self.dropped_items[uid] = limb
        # print(f"[Micro] Limb dropped: {bone_name} at ({x:.1f}, {y:.1f})") # 调试用

    def update(self, dt):
        player_pos_3d = (0,0,0)
        if self.player_entity:
            self._move_entity_with_slide(self.player_entity, dt)
            player_pos_3d = self.player_entity.pos_3d

        def check_vision(zombie_logic_obj, target_pos):
            return self.y_axis.check_vision_blocked(zombie_logic_obj, target_pos)

        AI_INTERVAL = 0.2 

        # 更新僵尸
        for uid, z in self.entities.items():
            if self.player_entity:
                z.think_timer -= dt
                if z.think_timer <= 0:
                    z.think_timer = AI_INTERVAL + random.uniform(0, 0.05) 
                    new_x, new_y, new_z = z.logic.update(AI_INTERVAL, player_pos_3d, check_vision_func=check_vision)
                    dx = new_x - z.x
                    dy = new_y - z.y
                    if AI_INTERVAL > 0:
                        z.vx = dx / AI_INTERVAL
                        z.vy = dy / AI_INTERVAL
                
                self._move_entity_with_slide(z, dt)
                z.logic.x = z.x
                z.logic.y = z.y
                z.logic.z = z.z

        # [新增] 更新掉落物 (处理消失)
        # 使用 list(keys) 避免遍历时修改字典报错
        for uid in list(self.dropped_items.keys()):
            item = self.dropped_items[uid]
            item.lifetime -= dt
            if item.lifetime <= 0:
                del self.dropped_items[uid]
                # print(f"[Micro] Limb despawned: {item.bone_name}") # 调试用

    # ... (_move_entity_with_slide, _check_collision 保持不变) ...
    def _move_entity_with_slide(self, entity: MicroEntity, dt):
        if entity.vx == 0 and entity.vy == 0:
            return
        new_x = entity.x + entity.vx * dt
        if not self._check_collision(new_x, entity.y, entity.radius):
            entity.x = new_x
        else:
            entity.vx = 0 
        new_y = entity.y + entity.vy * dt
        if not self._check_collision(entity.x, new_y, entity.radius):
            entity.y = new_y
        else:
            entity.vy = 0
        entity.x = max(0.5, min(SECTOR_WIDTH_M - 0.5, entity.x))
        entity.y = max(0.5, min(SECTOR_WIDTH_M - 0.5, entity.y))

    def _check_collision(self, x, y, radius):
        min_gx = math.floor((x - radius) / MICRO_GRID_SIZE)
        max_gx = math.floor((x + radius) / MICRO_GRID_SIZE)
        min_gy = math.floor((y - radius) / MICRO_GRID_SIZE)
        max_gy = math.floor((y + radius) / MICRO_GRID_SIZE)
        for gx in range(min_gx, max_gx + 1):
            for gy in range(min_gy, max_gy + 1):
                check_x = (gx * MICRO_GRID_SIZE) + (MICRO_GRID_SIZE/2)
                check_y = (gy * MICRO_GRID_SIZE) + (MICRO_GRID_SIZE/2)
                if self.y_axis.is_movement_blocked(check_x, check_y):
                    return True 
                if (gx, gy) in self.obstacles:
                    return True
        return False
