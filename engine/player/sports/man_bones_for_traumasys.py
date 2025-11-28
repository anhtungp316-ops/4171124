import math
from player.sports.man_bones_hitbox import HITBOX_CONFIG

class BoneTraumaRelay:
    """
    骨骼-创伤中继器 (屏幕空间版)
    """
    def __init__(self, skeleton, trauma_system):
        self.skeleton = skeleton
        self.trauma_system = trauma_system

    def handle_attack(self, screen_x, screen_y, projected_bones, scale, damage_amount, damage_type="穿刺"):
        hits = []

        for p in projected_bones:
            name = p['name']
            if name not in self.skeleton.bones: continue
            bone = self.skeleton.bones[name]
            
            trauma_key = bone.trauma_key
            if not trauma_key: continue

            # 半径查找
            radius_m = 0.05
            for key in HITBOX_CONFIG:
                if key in name:
                    radius_m = HITBOX_CONFIG[key]['r']
                    break
            
            # 米 -> 像素
            radius_px = radius_m * scale
            
            # 像素距离
            dist = self._point_to_segment_dist(
                screen_x, screen_y,
                p['x1'], p['y1'],
                p['x2'], p['y2']
            )

            if dist <= radius_px:
                hits.append((dist, trauma_key, name))

        if hits:
            hits.sort(key=lambda x: x[0])
            best_hit = hits[0]
            return self._apply_trauma(best_hit[1], best_hit[2], damage_amount, damage_type)
        
        return False, "未命中"

    def _apply_trauma(self, part_key, bone_name, amount, dtype):
        self.trauma_system.apply_damage(part_key, amount, dtype)
        part_name = self.trauma_system.parts[part_key].name
        return True, f"命中 {part_name} ({bone_name})! -{amount}"

    def _point_to_segment_dist(self, px, py, x1, y1, x2, y2):
        l2 = (x2 - x1)**2 + (y2 - y1)**2
        if l2 == 0: return math.hypot(px - x1, py - y1)
        t = ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / l2
        t = max(0, min(1, t))
        return math.hypot(px - (x1 + t*(x2-x1)), py - (y1 + t*(y2-y1)))
