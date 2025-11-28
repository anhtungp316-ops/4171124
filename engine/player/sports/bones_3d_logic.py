import math

class Vector3:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = x
        self.y = y
        self.z = z
    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
    def to_tuple(self):
        return (self.x, self.y, self.z)

class Matrix3x3:
    @staticmethod
    def from_euler(pitch, yaw, roll):
        cx, sx = math.cos(pitch), math.sin(pitch)
        cy, sy = math.cos(yaw), math.sin(yaw)
        cz, sz = math.cos(roll), math.sin(roll)
        m00 = cy * cz
        m01 = -cx * sz + sx * sy * cz
        m02 = sx * sz + cx * sy * cz
        m10 = cy * sz
        m11 = cx * cz + sx * sy * sz
        m12 = -sx * cz + cx * sy * sz
        m20 = -sy
        m21 = sx * cy
        m22 = cx * cy
        return [[m00, m01, m02], [m10, m11, m12], [m20, m21, m22]]

    @staticmethod
    def multiply_vec(m, v: Vector3):
        x = m[0][0]*v.x + m[0][1]*v.y + m[0][2]*v.z
        y = m[1][0]*v.x + m[1][1]*v.y + m[1][2]*v.z
        z = m[2][0]*v.x + m[2][1]*v.y + m[2][2]*v.z
        return Vector3(x, y, z)

    @staticmethod
    def multiply_mat(m1, m2):
        result = [[0]*3 for _ in range(3)]
        for i in range(3):
            for j in range(3):
                for k in range(3):
                    result[i][j] += m1[i][k] * m2[k][j]
        return result

# --- 骨骼工程参数 ---
CM_TO_M = 0.01

BONE_CONFIG = {
    'Pelvis':   20.0 * CM_TO_M, 
    'Abd':      15.0 * CM_TO_M, 
    'Chest':    20.0 * CM_TO_M, 
    'Neck':     10.0 * CM_TO_M, 
    'Head':     20.0 * CM_TO_M, 
    'Clavicle': 25.0 * CM_TO_M, 
    'Hip':      15.0 * CM_TO_M, 
    'UArm':     25.0 * CM_TO_M, 
    'FArm':     25.0 * CM_TO_M, 
    'Hand':     15.0 * CM_TO_M, 
    'Thigh':    40.0 * CM_TO_M, 
    'Calf':     45.0 * CM_TO_M, 
    'Foot':      5.0 * CM_TO_M, 
}

TRAUMA_MAP = {
    'pelvis': 'Pelvis', 'abd': 'Abd', 'chest': 'Chest', 'neck': 'Neck', 'head': 'Head',
    'left_clavicle': 'Chest', 'right_clavicle': 'Chest',
    'left_hip': 'Pelvis', 'right_hip': 'Pelvis',
    'left_uarm': 'LArm', 'left_farm': 'LForearm', 'left_hand': 'LHand',    
    'right_uarm': 'RArm', 'right_farm': 'RForearm', 'right_hand': 'RHand',
    'left_thigh': 'LThigh', 'left_calf': 'LCalf', 'left_foot': 'LFoot',    
    'right_thigh': 'RThigh', 'right_calf': 'RCalf', 'right_foot': 'RFoot',
}

class BoneNode3D:
    def __init__(self, name, length):
        self.name = name
        self.length = length
        self.parent = None
        self.children = []
        self.base_rx = 0.0
        self.base_ry = 0.0
        self.base_rz = 0.0
        self.rx = 0.0 
        self.ry = 0.0 
        self.rz = 0.0 
        self.world_start = Vector3()
        self.world_end = Vector3()
        self.world_rot_matrix = None 
        self.is_broken = False
        self.is_severed = False
        self.trauma_key = TRAUMA_MAP.get(name, None)

    def add_child(self, child):
        child.parent = self
        self.children.append(child)
        return child

    def update(self, parent_world_end, parent_rot_matrix):
        if self.is_severed: return
        
        total_rx = self.base_rx + self.rx
        total_ry = self.base_ry + self.ry
        total_rz = self.base_rz + self.rz
        
        local_mat = Matrix3x3.from_euler(total_rx, total_ry, total_rz)
        
        if parent_rot_matrix:
            self.world_rot_matrix = Matrix3x3.multiply_mat(parent_rot_matrix, local_mat)
        else:
            self.world_rot_matrix = local_mat
        
        self.world_start = parent_world_end
        default_vec = Vector3(0, self.length, 0)
        rotated_vec = Matrix3x3.multiply_vec(self.world_rot_matrix, default_vec)
        self.world_end = self.world_start + rotated_vec
        
        for child in self.children:
            child.update(self.world_end, self.world_rot_matrix)

class Skeleton3D:
    def __init__(self):
        self.bones = {}
        self.root = None
        self.build_structure()
        self.camera_pitch = 0.0
        self.camera_yaw = 0.0
        self.camera_scale = 1.0

    def build_structure(self):
        self.root = BoneNode3D("root", 0.0)
        self.bones['root'] = self.root

        pelvis = self.root.add_child(BoneNode3D("pelvis", BONE_CONFIG['Pelvis']))
        self.bones['pelvis'] = pelvis
        
        abd = pelvis.add_child(BoneNode3D("abd", BONE_CONFIG['Abd']))
        self.bones['abd'] = abd
        
        chest = abd.add_child(BoneNode3D("chest", BONE_CONFIG['Chest']))
        self.bones['chest'] = chest
        
        neck = chest.add_child(BoneNode3D("neck", BONE_CONFIG['Neck']))
        self.bones['neck'] = neck
        
        head = neck.add_child(BoneNode3D("head", BONE_CONFIG['Head']))
        self.bones['head'] = head

        l_clav = chest.add_child(BoneNode3D("left_clavicle", BONE_CONFIG['Clavicle']))
        l_clav.base_rz = math.radians(90)
        self.bones['left_clavicle'] = l_clav
        l_uarm = l_clav.add_child(BoneNode3D("left_uarm", BONE_CONFIG['UArm']))
        l_uarm.base_rz = math.radians(90) 
        self.bones['left_uarm'] = l_uarm
        l_farm = l_uarm.add_child(BoneNode3D("left_farm", BONE_CONFIG['FArm']))
        self.bones['left_farm'] = l_farm
        l_hand = l_farm.add_child(BoneNode3D("left_hand", BONE_CONFIG['Hand']))
        self.bones['left_hand'] = l_hand

        r_clav = chest.add_child(BoneNode3D("right_clavicle", BONE_CONFIG['Clavicle']))
        r_clav.base_rz = math.radians(-90)
        self.bones['right_clavicle'] = r_clav
        r_uarm = r_clav.add_child(BoneNode3D("right_uarm", BONE_CONFIG['UArm']))
        r_uarm.base_rz = math.radians(-90) 
        self.bones['right_uarm'] = r_uarm
        r_farm = r_uarm.add_child(BoneNode3D("right_farm", BONE_CONFIG['FArm']))
        self.bones['right_farm'] = r_farm
        r_hand = r_farm.add_child(BoneNode3D("right_hand", BONE_CONFIG['Hand']))
        self.bones['right_hand'] = r_hand

        l_hip = self.root.add_child(BoneNode3D("left_hip", BONE_CONFIG['Hip']))
        l_hip.base_rz = math.radians(90)
        self.bones['left_hip'] = l_hip
        l_thigh = l_hip.add_child(BoneNode3D("left_thigh", BONE_CONFIG['Thigh']))
        l_thigh.base_rz = math.radians(90)
        self.bones['left_thigh'] = l_thigh
        l_calf = l_thigh.add_child(BoneNode3D("left_calf", BONE_CONFIG['Calf']))
        self.bones['left_calf'] = l_calf
        l_foot = l_calf.add_child(BoneNode3D("left_foot", BONE_CONFIG['Foot']))
        l_foot.base_rx = math.radians(45) 
        self.bones['left_foot'] = l_foot

        r_hip = self.root.add_child(BoneNode3D("right_hip", BONE_CONFIG['Hip']))
        r_hip.base_rz = math.radians(-90)
        self.bones['right_hip'] = r_hip
        r_thigh = r_hip.add_child(BoneNode3D("right_thigh", BONE_CONFIG['Thigh']))
        r_thigh.base_rz = math.radians(-90)
        self.bones['right_thigh'] = r_thigh
        r_calf = r_thigh.add_child(BoneNode3D("right_calf", BONE_CONFIG['Calf']))
        self.bones['right_calf'] = r_calf
        r_foot = r_calf.add_child(BoneNode3D("right_foot", BONE_CONFIG['Foot']))
        r_foot.base_rx = math.radians(45)
        self.bones['right_foot'] = r_foot

    def sync_with_trauma(self, trauma_system):
        for bone in self.bones.values():
            if not bone.trauma_key: continue
            if bone.trauma_key in trauma_system.parts:
                part = trauma_system.parts[bone.trauma_key]
                bone.is_severed = part.is_severed or part.is_missing
                if part.current_hp <= 0 and not bone.is_severed:
                    bone.is_broken = True
                else:
                    bone.is_broken = False

    def update_pose(self, root_x, root_y, root_z=0):
        start_pos = Vector3(root_x, root_y, root_z)
        self.root.update(start_pos, None)

    def get_projected_bones(self, screen_cx, screen_cy, scale=100.0):
        """
        [核心] 计算 3D 骨骼在 2D 屏幕上的投影
        :param screen_cx, screen_cy: 屏幕中心点偏移 (通常是玩家Sprite位置)
        :param scale: 缩放比例 (Pixels per Meter)
        :return: 包含屏幕坐标 (x1, y1, x2, y2) 的字典列表
        """
        projected = []
        
        # 摄像机旋转矩阵
        cam_mat = Matrix3x3.from_euler(self.camera_pitch, self.camera_yaw, 0)
        
        for name, bone in self.bones.items():
            if name == 'root': continue
            if bone.is_severed: continue
            
            # 1. 获取骨骼相对于 root 的局部坐标
            # 我们需要把骨骼 "摆" 在屏幕中心点，并应用旋转
            root_pos = self.bones['root'].world_start
            
            # 计算相对向量
            rel_start = Vector3(
                bone.world_start.x - root_pos.x,
                bone.world_start.y - root_pos.y,
                bone.world_start.z - root_pos.z
            )
            rel_end = Vector3(
                bone.world_end.x - root_pos.x,
                bone.world_end.y - root_pos.y,
                bone.world_end.z - root_pos.z
            )
            
            # 2. 应用摄像机旋转
            p1 = Matrix3x3.multiply_vec(cam_mat, rel_start)
            p2 = Matrix3x3.multiply_vec(cam_mat, rel_end)
            
            # 3. 投影到屏幕 (Screen Space)
            # 直接加上屏幕中心点偏移
            # 注意：这里 Y 轴向上为正，Z 轴为深度
            # 如果你的游戏是等轴测，X 是右下，Y 是右上?
            # 不，这里我们是在 "立绘" 空间画骨骼，直接 X=ScreenX, Y=ScreenY 即可
            # 骨骼本身是直立的。
            
            s_x1 = screen_cx + p1.x * scale
            s_y1 = screen_cy + p1.y * scale
            s_x2 = screen_cx + p2.x * scale
            s_y2 = screen_cy + p2.y * scale
            
            # 计算深度用于排序
            avg_z = (p1.z + p2.z) / 2
            
            projected.append({
                'name': name,
                'x1': s_x1, 'y1': s_y1, 'x2': s_x2, 'y2': s_y2,
                'z': avg_z,
                'is_broken': bone.is_broken,
                # 投影长度 (用于 Hitbox 胶囊体)
                'proj_len': math.sqrt((s_x2-s_x1)**2 + (s_y2-s_y1)**2)
            })
            
        # 按深度排序 (Z-Sort)
        projected.sort(key=lambda b: b['z'])
        
        return projected
