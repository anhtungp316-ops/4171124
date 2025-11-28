import math

class ManBonesInMicroMap:
    """
    骨骼微观逻辑总成
    职责：
    1. 烂肉物理 (Ragdoll): 如果部位损毁，覆盖动画角度使其下垂。
    2. 断肢掉落 (Drop): 如果部位断裂，在微观地图生成实体。
    """
    def __init__(self, skeleton, trauma_system, micro_map_system=None):
        self.skeleton = skeleton
        self.trauma = trauma_system
        self.micro_map = micro_map_system
        
        # 记录已掉落的骨头，防止重复生成
        self.dropped_bones = set()

    def update(self):
        """每帧调用"""
        for bone in self.skeleton.bones.values():
            if not bone.trauma_key: continue
            if bone.trauma_key not in self.trauma.parts: continue
                
            part = self.trauma.parts[bone.trauma_key]
            
            # --- 1. 烂肉逻辑 (覆盖动画) ---
            # 条件: HP <= 0 但没断，或者父节点烂了
            parent_broken = bone.parent and bone.parent.is_broken
            if part.is_destroyed or parent_broken:
                bone.is_broken = True
                self._apply_limp_physics(bone)
            else:
                bone.is_broken = False

            # --- 2. 断肢与掉落逻辑 ---
            # 条件: 物理截断或父节点丢失
            parent_severed = bone.parent and bone.parent.is_severed
            if part.is_severed or part.is_missing or parent_severed:
                bone.is_severed = True
                
                # 触发掉落 (仅一次)
                if self.micro_map and bone.name not in self.dropped_bones:
                    self.dropped_bones.add(bone.name)
                    
                    # 使用世界坐标掉落
                    drop_x = bone.world_start.x
                    drop_y = bone.world_start.y
                    # 兜底
                    if drop_x == 0 and drop_y == 0 and self.skeleton.root:
                        drop_x = self.skeleton.root.world_start.x
                        drop_y = self.skeleton.root.world_start.y
                        
                    self.micro_map.spawn_limb(drop_x, drop_y, bone.name)
            else:
                bone.is_severed = False

    def _apply_limp_physics(self, bone):
        """让烂肉自然下垂 (归零或特定角度)"""
        # 在 3D 骨骼中，base_angle 已经定义了 T-pose。
        # 如果我们把动画旋转 (rx, ry, rz) 全部设为 0，
        # 骨骼就会回到初始绑定的 T-Pose 状态。
        # 但 T-Pose 是平举的，我们想要的是下垂。
        
        # 根据部位不同，施加一个"重力旋转"
        if 'uarm' in bone.name:
            # 大臂：向下垂 (绕 Y 轴或 Z 轴转？取决于坐标系)
            # 假设 Z 垂直。
            if 'left' in bone.name:
                bone.rz = -1.4 # 左臂向下
            else:
                bone.rz = 1.4  # 右臂向下
                
        elif 'farm' in bone.name:
            bone.rx = 0.0 # 小臂伸直
            
        elif 'head' in bone.name:
            bone.rx = 0.5 # 歪头
            
        else:
            # 其他部位默认无力 (归零)
            bone.rx = 0.0
            bone.ry = 0.0
            bone.rz = 0.0
