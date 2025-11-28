import json
import os
import math
import sys

# 路径补丁
current_dir = os.path.dirname(os.path.abspath(__file__))
# 尝试找到 engine 根目录
try:
    # 假设结构是 engine/player/sports/animebasic/
    project_root = os.path.abspath(os.path.join(current_dir, '../../../'))
    if project_root not in sys.path:
        sys.path.append(project_root)
except:
    pass

from player.sports.bones_3d_logic import Skeleton3D

# [核心] 动作列表 - 供 UI 的下拉菜单使用
ACTION_NAMES = [
    "Walk", "Run", "Jump", "Crouch_Walk", "Injured_Walk", "Climb_Stairs",
    "Custom_0", "Custom_1", "Custom_2", "Custom_3", "Custom_4",
    "Custom_5", "Custom_6", "Custom_7", "Custom_8", "Custom_9"
]

SAVE_DIR = os.path.abspath(os.path.join(current_dir, "../moveanime"))

class AnimeEditLogic:
    def __init__(self):
        self.skeleton = Skeleton3D()
        self.skeleton.camera_yaw = 0.6
        
        self.animation_data = {}
        self.current_action = "Walk"
        self.current_frame = 0
        self.selected_bone = "chest"
        
        self._init_empty_data()
        self.load_data()

    def _init_empty_data(self):
        for action in ACTION_NAMES:
            frames = []
            for _ in range(6):
                frames.append({}) 
            self.animation_data[action] = frames

    def save_data(self):
        if not os.path.exists(SAVE_DIR): os.makedirs(SAVE_DIR)
        path = os.path.join(SAVE_DIR, "bones_data.json")
        try:
            with open(path, 'w') as f:
                json.dump(self.animation_data, f)
            print(f">>> 数据已保存至: {path}")
            return True
        except Exception as e:
            print(f"保存失败: {e}")
            return False

    def load_data(self):
        path = os.path.join(SAVE_DIR, "bones_data.json")
        if os.path.exists(path):
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                    # 简单的数据合并/验证
                    for act, frames in data.items():
                        if act in self.animation_data and isinstance(frames, list):
                            self.animation_data[act] = frames
                print(">>> 数据已加载")
            except Exception as e:
                print(f"加载失败: {e}")

    def update_bone_rotation(self, axis, value):
        """更新当前选中骨骼的旋转数据"""
        if self.current_action not in self.animation_data: return
        
        frames = self.animation_data[self.current_action]
        if self.current_frame >= len(frames): return
        
        frame_data = frames[self.current_frame]
        
        if self.selected_bone not in frame_data:
            frame_data[self.selected_bone] = [0.0, 0.0, 0.0]
        
        idx = 0 if axis == 'rx' else (1 if axis == 'ry' else 2)
        frame_data[self.selected_bone][idx] = value
        
        # 实时更新骨架对象
        if self.selected_bone in self.skeleton.bones:
            bone = self.skeleton.bones[self.selected_bone]
            setattr(bone, axis, value)

    def get_current_bone_rotation(self):
        """获取当前选中骨骼的 [rx, ry, rz]"""
        if self.current_action not in self.animation_data: return [0.0, 0.0, 0.0]
        frames = self.animation_data[self.current_action]
        if self.current_frame >= len(frames): return [0.0, 0.0, 0.0]
        
        frame_data = frames[self.current_frame]
        return frame_data.get(self.selected_bone, [0.0, 0.0, 0.0])

    def apply_current_frame_to_skeleton(self):
        """将当前帧的数据应用到骨架模型上"""
        # 1. 重置
        for bone in self.skeleton.bones.values():
            bone.rx = 0.0
            bone.ry = 0.0
            bone.rz = 0.0
            
        # 2. 应用
        if self.current_action in self.animation_data:
            frames = self.animation_data[self.current_action]
            if self.current_frame < len(frames):
                frame_data = frames[self.current_frame]
                for b_name, b_rots in frame_data.items():
                    if b_name in self.skeleton.bones:
                        bone = self.skeleton.bones[b_name]
                        bone.rx, bone.ry, bone.rz = b_rots
                
        # 3. FK 计算
        self.skeleton.update_pose(0, 0, 0)

    def get_bone_at_point(self, mouse_x, mouse_y, projected_bones, threshold=15.0):
        closest_bone = None
        min_dist = float('inf')
        
        for p in projected_bones:
            dx = p['x1'] - mouse_x
            dy = p['y1'] - mouse_y
            dist_sq = dx*dx + dy*dy
            
            if dist_sq < threshold * threshold:
                if dist_sq < min_dist:
                    min_dist = dist_sq
                    closest_bone = p['name']
        
        return closest_bone
