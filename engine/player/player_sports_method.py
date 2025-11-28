import sys
import os
import math

# [重要] 移除了 try-except 塊，這樣如果導入失敗，你會看到具體的 ImportError
from player.sports.bones_3d_logic import Skeleton3D
from player.trauma_sys import TraumaSystem
from player.sports.man_bones_hitbox import ManBonesHitbox
from player.sports.man_bones_break_logic import ManBoneBreakLogic
from player.sports.bones_anime_controller import BonesAnimeController
from player.sports.man_bones_break_inmicromap_logic import LimbDropManager

class PlayerSportsMethod:
    """
    玩家軀體管理器
    """
    # [修改] 增加 trauma_system 參數，默認為 None
    def __init__(self, micro_map_system=None, trauma_system=None):
        # [修改] 如果外部傳入了 trauma_system 就用外部的，否則自己創建一個
        # 這是修復斷肢不觸發的關鍵：確保骨骼監聽的是受傷的那個創傷系統
        self.trauma = trauma_system if trauma_system else TraumaSystem()
        
        self.skeleton = Skeleton3D()
        
        self.hitbox = ManBonesHitbox(self.skeleton, self.trauma)
        self.break_ctrl = ManBoneBreakLogic(self.skeleton, self.trauma)
        self.anime_ctrl = BonesAnimeController()
        
        self.limb_dropper = LimbDropManager(self.skeleton, micro_map_system)
        self.last_projected_bones = []

    def update(self, dt, move_dir_x, move_dir_y, player_lx, player_ly):
        # 1. 動畫
        is_moving = (abs(move_dir_x) > 0.01 or abs(move_dir_y) > 0.01)
        if is_moving:
            self.anime_ctrl.play("Walk", speed=8.0)
            
            # [核心修復] 修正朝向
            target_angle = math.atan2(move_dir_y, move_dir_x) + math.pi
            
            # 平滑轉向
            curr = self.skeleton.camera_yaw 
            diff = target_angle - curr
            while diff > math.pi: diff -= 2*math.pi
            while diff < -math.pi: diff += 2*math.pi
            
            self.skeleton.camera_yaw += diff * 0.2
            
        else:
            self.anime_ctrl.play("Idle", speed=1.0)
            
        self.anime_ctrl.update(self.skeleton, dt)
        self.break_ctrl.update()
        self.skeleton.sync_with_trauma(self.trauma)
        
        # 物理位置更新
        self.skeleton.update_pose(0, 0, 0.9)
        
        # [核心] 傳入玩家坐標，以便斷肢生成在正確位置
        self.limb_dropper.update(player_lx, player_ly)
        
        self.trauma.tick(dt)

    def handle_hit(self, screen_x, screen_y, projected_bones, scale_ppm, damage=50):
        if not projected_bones: return False, "No Data"
        return self.hitbox.handle_attack(screen_x, screen_y, projected_bones, scale_ppm, damage=damage)
