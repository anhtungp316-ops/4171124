import json
import os
import math

class BonesAnimeController:
    """
    骨骼动画运行时控制器 (3D版)
    """
    def __init__(self):
        self.data = {}
        self.current_action = "Idle"
        self.frame_index = 0.0
        self.play_speed = 10.0
        self.is_loop = True
        
        self._generate_default_data()
        self._load_data()

    def _generate_default_data(self):
        self.data = {}
        action_names = [
            "Walk", "Run", "Jump", "Crouch_Walk", "Injured_Walk", "Climb_Stairs",
            "Custom_0", "Custom_1", "Custom_2", "Custom_3", "Custom_4",
            "Custom_5", "Custom_6", "Custom_7", "Custom_8", "Custom_9"
        ]

        for action in action_names:
            frames = []
            for i in range(6):
                frame_pose = {}
                if action == "Walk":
                    phase = (i / 6.0) * math.pi * 2
                    frame_pose['left_thigh'] = [math.sin(phase) * 0.5, 0, 0]
                    frame_pose['right_thigh'] = [math.sin(phase + math.pi) * 0.5, 0, 0]
                    frame_pose['left_uarm'] = [math.sin(phase + math.pi) * 0.5, 0, 0]
                    frame_pose['right_uarm'] = [math.sin(phase) * 0.5, 0, 0]
                frames.append(frame_pose)
            self.data[action] = frames
        
        idle_frames = []
        for i in range(6):
            breath = math.sin((i / 6.0) * math.pi * 2) * 0.05
            idle_frames.append({
                'left_uarm': [0, 0, breath],
                'right_uarm': [0, 0, -breath]
            })
        self.data["Idle"] = idle_frames
        print("[AnimeCtrl] 已生成默认 3D 动画数据")

    def _load_data(self):
        path = os.path.join(os.path.dirname(__file__), "moveanime/bones_data.json")
        if os.path.exists(path):
            try:
                with open(path, 'r') as f:
                    file_data = json.load(f)
                    for act, frames in file_data.items():
                        self.data[act] = frames
                print(f"[AnimeCtrl] 成功加载外部动画文件: {path}")
            except Exception as e:
                print(f"[AnimeCtrl] 加载文件失败: {e}")

    def play(self, action_name, speed=10.0, loop=True):
        if action_name != self.current_action:
            if action_name not in self.data: return
            self.current_action = action_name
            self.frame_index = 0.0 
            self.play_speed = speed
            self.is_loop = loop

    def update(self, skeleton_3d, dt):
        if self.current_action not in self.data: return 

        frames = self.data[self.current_action]
        total_frames = len(frames)
        if total_frames < 2: return

        self.frame_index += dt * self.play_speed
        if self.frame_index >= total_frames:
            if self.is_loop:
                self.frame_index %= total_frames
            else:
                self.frame_index = total_frames - 0.01

        idx_curr = int(self.frame_index)
        idx_next = (idx_curr + 1) % total_frames
        alpha = self.frame_index - idx_curr
        
        pose_curr = frames[idx_curr]
        pose_next = frames[idx_next]
        
        for bone_name, bone in skeleton_3d.bones.items():
            # [修复核心] 跳过 root 骨骼，防止动画数据重置了玩家的转向
            if bone_name == 'root': continue
            
            rot_curr = pose_curr.get(bone_name, [0.0, 0.0, 0.0])
            rot_next = pose_next.get(bone_name, [0.0, 0.0, 0.0])
            
            if not bone.is_broken:
                bone.rx = rot_curr[0] + (rot_next[0] - rot_curr[0]) * alpha
                bone.ry = rot_curr[1] + (rot_next[1] - rot_curr[1]) * alpha
                bone.rz = rot_curr[2] + (rot_next[2] - rot_curr[2]) * alpha
