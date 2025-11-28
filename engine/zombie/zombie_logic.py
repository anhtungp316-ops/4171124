import math
import random

# --- 配置参数 ---
STATE_IDLE = 0   
STATE_CHASE = 1  

# [数值调整] 
# 索敌距离: 12m (约380px, 屏幕的1/3) -> 靠近才发现
VISION_RANGE_IDLE = 12.0   

# [修复核心问题] 丢失距离: 
# 原来 100m = 3200px (太远了)
# 改为 40m = 1280px (刚好跑出一屏幕就丢失)
VISION_RANGE_CHASE = 40.0 

SPEED_IDLE = 0.5
SPEED_CHASE = 1.0

ATTACK_RANGE = 0.8         
ATTACK_COOLDOWN = 2.0      
ATTACK_DAMAGE = 20         

class ZombieLogic:
    def __init__(self, uid, x, y, z=0.0):
        self.uid = uid
        self.x = x
        self.y = y
        self.z = z
        
        self.state = STATE_IDLE
        self.target_pos = None     
        self.wander_timer = 0.0    
        
        self.attack_timer = 0.0    

    def update(self, dt, player_pos_3d, check_vision_func=None):
        if self.attack_timer > 0:
            self.attack_timer -= dt

        px, py, pz = player_pos_3d
        
        dx = px - self.x
        dy = py - self.y
        dz = pz - self.z
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)

        # 视觉阻挡检测
        is_vision_blocked = False
        if check_vision_func:
            is_vision_blocked = check_vision_func(self, player_pos_3d)

        # --- 状态机逻辑 ---
        if self.state == STATE_IDLE:
            # 状态0 -> 状态1 (索敌)
            # 条件: 进入12米范围 且 无阻挡
            if dist <= VISION_RANGE_IDLE and not is_vision_blocked:
                self._switch_to_chase()
            else:
                self._process_idle_movement(dt)

        elif self.state == STATE_CHASE:
            # 状态1 -> 状态0 (丢失)
            # 条件: 距离超过 40米 (跑出一屏)
            if dist > VISION_RANGE_CHASE:
                self._switch_to_idle()
            else:
                self._process_chase_movement(dt, px, py, pz, dist)

        return self.x, self.y, self.z

    def try_attack(self, trauma_sys):
        if self.attack_timer <= 0:
            parts = ['LArm', 'RArm', 'LThigh', 'RThigh', 'Chest', 'Back']
            target_part = random.choice(parts)
            trauma_sys.apply_damage(target_part, ATTACK_DAMAGE, "丧尸撕咬")
            self.attack_timer = ATTACK_COOLDOWN
            return True
        return False

    def _switch_to_chase(self):
        self.state = STATE_CHASE

    def _switch_to_idle(self):
        self.state = STATE_IDLE
        self.target_pos = None

    def _process_chase_movement(self, dt, px, py, pz, dist):
        if dist < 0.1: return 

        speed = SPEED_CHASE
        vx = (px - self.x) / dist
        vy = (py - self.y) / dist
        
        self.x += vx * speed * dt
        self.y += vy * speed * dt

    def _process_idle_movement(self, dt):
        self.wander_timer -= dt
        
        if self.target_pos is None or self.wander_timer <= 0:
            angle = random.uniform(0, 6.28)
            dist = random.uniform(2.0, 5.0)
            self.target_pos = (
                self.x + math.cos(angle) * dist,
                self.y + math.sin(angle) * dist
            )
            self.wander_timer = random.uniform(3.0, 8.0) 

        tx, ty = self.target_pos
        dx = tx - self.x
        dy = ty - self.y
        dist = math.sqrt(dx*dx + dy*dy)

        if dist > 0.1:
            speed = SPEED_IDLE
            self.x += (dx / dist) * speed * dt
            self.y += (dy / dist) * speed * dt
