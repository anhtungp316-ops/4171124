import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.abspath(os.path.join(current_dir, '../../../')))

from player.sports.bones_3d_logic import Skeleton3D
from player.trauma_sys import TraumaSystem 
from player.sports.man_bones_hitbox import ManBonesHitbox # 确保引用的是新文件
from player.sports.man_bones_break_logic import ManBoneBreakLogic
from player.sports.bones_anime_controller import BonesAnimeController

ACTION_NAMES = [
    "Walk", "Run", "Jump", "Crouch_Walk", "Injured_Walk", "Climb_Stairs",
    "Custom_0", "Custom_1", "Custom_2", "Custom_3", "Custom_4",
    "Custom_5", "Custom_6", "Custom_7", "Custom_8", "Custom_9"
]

class TesterLogic:
    def __init__(self):
        self.trauma = TraumaSystem()
        self.skeleton = Skeleton3D()
        
        self.hitbox = ManBonesHitbox(self.skeleton, self.trauma)
        self.break_ctrl = ManBoneBreakLogic(self.skeleton, self.trauma)
        self.anime_ctrl = BonesAnimeController()
        
        self.move_dir = 0 
        self.current_speed = 1.0
        self.is_loop = True

    def update(self, dt):
        self.anime_ctrl.update(self.skeleton, dt)
        self.break_ctrl.update()
        
        # 同步断肢
        for bone in self.skeleton.bones.values():
            if not bone.trauma_key: continue
            if bone.trauma_key in self.trauma.parts:
                part = self.trauma.parts[bone.trauma_key]
                bone.is_severed = part.is_severed or part.is_missing

        self.skeleton.update_pose(0, 0, 0)

    def play_animation(self, action_name):
        speed = 1.0
        if "Walk" in action_name: speed = 8.0
        elif "Run" in action_name: speed = 12.0
        elif "Jump" in action_name: speed = 5.0
        
        loop = "Death" not in action_name
        self.anime_ctrl.play(action_name, speed=speed, loop=loop)
        return f"Playing: {action_name}"

    def handle_shoot(self, screen_x, screen_y, projected_bones, scale):
        """
        [修复] 接收屏幕坐标和投影数据
        """
        hit, msg = self.hitbox.handle_attack(
            screen_x, screen_y, 
            projected_bones, 
            scale, 
            damage=50, 
            damage_type="9mm Pistol"
        )
        return hit, msg

    def reset(self):
        self.trauma = TraumaSystem()
        self.skeleton = Skeleton3D()
        self.hitbox.skeleton = self.skeleton
        self.hitbox.trauma_system = self.trauma
        self.break_ctrl.skeleton = self.skeleton
        self.break_ctrl.trauma = self.trauma
        return "System Reset"
