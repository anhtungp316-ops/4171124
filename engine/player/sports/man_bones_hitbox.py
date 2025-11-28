import math

# --- 判定箱配置 (半径 r) ---
CM_TO_M = 0.01

# [微调] 稍微加大一点点，保证 32 PPM 下至少有 3-4 像素宽，方便点击
HITBOX_CONFIG = {
    'head':     {'r': 9.0 * CM_TO_M}, 
    'neck':     {'r': 5.0 * CM_TO_M},
    'chest':    {'r': 12.0 * CM_TO_M},
    'abd':      {'r': 11.0 * CM_TO_M},
    'pelvis':   {'r': 12.0 * CM_TO_M},
    'uarm':     {'r': 5.0 * CM_TO_M}, 
    'farm':     {'r': 4.5 * CM_TO_M},
    'hand':     {'r': 4.0 * CM_TO_M},
    'thigh':    {'r': 7.0 * CM_TO_M},
    'calf':     {'r': 5.0 * CM_TO_M},
    'foot':     {'r': 4.5 * CM_TO_M},
}

class ManBonesHitbox:
    def __init__(self, skeleton, trauma_system):
        self.skeleton = skeleton
        self.trauma_system = trauma_system

    def handle_attack(self, screen_x, screen_y, projected_bones, scale_ppm, damage=0, damage_type="穿刺"):
        hits = [] 
        
        for p in projected_bones:
            name = p['name']
            if name not in self.skeleton.bones: continue
            bone = self.skeleton.bones[name]
            if not bone.trauma_key: continue
            
            radius_m = 0.05 # 默认半径微调
            for key in HITBOX_CONFIG:
                if key in name:
                    radius_m = HITBOX_CONFIG[key]['r']
                    break
            
            radius_px = radius_m * scale_ppm
            
            dist_px = self._point_to_cylinder_dist(
                screen_x, screen_y,
                p['x1'], p['y1'],
                p['x2'], p['y2']
            )
            
            if dist_px <= radius_px:
                hits.append((dist_px, bone.trauma_key, name))

        if hits:
            hits.sort(key=lambda x: x[0]) 
            best_hit = hits[0]
            self.trauma_system.apply_damage(best_hit[1], damage, damage_type)
            part_name = self.trauma_system.parts[best_hit[1]].name
            return True, f"命中: {part_name} ({best_hit[2]}) -{damage}"
            
        return False, "未命中"

    def _point_to_cylinder_dist(self, px, py, x1, y1, x2, y2):
        l2 = (x2 - x1)**2 + (y2 - y1)**2
        if l2 == 0: return float('inf')
        t = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / l2
        if t < 0.0 or t > 1.0: return float('inf')
        proj_x = x1 + t * (x2 - x1)
        proj_y = y1 + t * (y2 - y1)
        return math.hypot(px - proj_x, py - proj_y)
