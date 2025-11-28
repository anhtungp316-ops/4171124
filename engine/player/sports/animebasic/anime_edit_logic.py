import json
import os
import math
import sys

# 路径补丁
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.abspath(os.path.join(current_dir, '../../../')))

from player.sports.bones_3d_logic import Skeleton3D

ACTION_NAMES = [
    "Walk", "Run", "Jump", "Crouch_Walk", "Injured_Walk", "Climb_Stairs",
    "Custom_0", "Custom_1", "Custom_2", "Custom_3", "Custom_4",
    "Custom_5", "Custom_6", "Custom_7", "Custom_8", "Custom_9"
]

SAVE_DIR = os.path.abspath(os.path.join(current_dir, "../moveanime"))

class AnimeEditLogic:
    def __init__(self):
        self.skeleton = Skeleton3D()
        # 默认给一点视角
        self.skeleton.camera_yaw = 0.6
        
        self.animation_data = {}
        self.current_action = "Walk"
        self.current_frame = 0
        self.selected_bone = "chest" # 默认选中胸部
        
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
                    valid_data = {}
                    for act, frames in data.items():
                        if not isinstance(frames, list): continue
                        new_frames = []
                        for frame in frames:
                            new_frame = {}
                            for b_name, val in frame.items():
                                if isinstance(val, list) and len(val) == 3:
                                    new_frame[b_name] = val
                            new_frames.append(new_frame)
                        valid_data[act] = new_frames
                    
                    for k, v in valid_data.items():
                        self.animation_data[k] = v
                print(">>> 数据已加载")
            except Exception as e:
                print(f"加载失败: {e}")

    def update_bone_rotation(self, axis, value):
        """更新当前选中骨骼的旋转数据"""
        frame_data = self.animation_data[self.current_action][self.current_frame]
        if self.selected_bone not in frame_data:
            frame_data[self.selected_bone] = [0.0, 0.0, 0.0]
        
        idx = 0 if axis == 'rx' else (1 if axis == 'ry' else 2)
        frame_data[self.selected_bone][idx] = value
        
        # 实时更新骨架对象
        bone = self.skeleton.bones[self.selected_bone]
        setattr(bone, axis, value)

    def get_current_bone_rotation(self):
        """获取当前选中骨骼的 [rx, ry, rz]"""
        frame_data = self.animation_data[self.current_action][self.current_frame]
        return frame_data.get(self.selected_bone, [0.0, 0.0, 0.0])

    def apply_current_frame_to_skeleton(self):
        """将当前帧的数据应用到骨架模型上"""
        
        # [核心修复] 1. 先将所有骨骼重置为初始状态 (0度)
        # 这一步至关重要，防止上一帧的数据污染当前帧
        for bone in self.skeleton.bones.values():
            bone.rx = 0.0
            bone.ry = 0.0
            bone.rz = 0.0
            
        # 2. 应用当前帧有记录的数据
        frame_data = self.animation_data[self.current_action][self.current_frame]
        for b_name, b_rots in frame_data.items():
            if b_name in self.skeleton.bones:
                bone = self.skeleton.bones[b_name]
                bone.rx, bone.ry, bone.rz = b_rots
                
        # 3. 更新 FK 计算
        self.skeleton.update_pose(0, 0, 0)

    def get_bone_at_point(self, mouse_x, mouse_y, projected_bones, threshold=15.0):
        """检测鼠标点击了哪个骨骼"""
        closest_bone = None
        min_dist = float('inf')
        
        for p in projected_bones:
            # 检查关节圆点
            dx = p['x1'] - mouse_x
            dy = p['y1'] - mouse_y
            dist_sq = dx*dx + dy*dy
            
            if dist_sq < threshold * threshold:
                if dist_sq < min_dist:
                    min_dist = dist_sq
                    closest_bone = p['name']
        
        return closest_bone
