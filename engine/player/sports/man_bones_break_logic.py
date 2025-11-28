import math

class ManBoneBreakLogic:
    """
    骨骼斷裂與損毀邏輯控制器 (3D 適配版)
    """
    def __init__(self, skeleton, trauma_system):
        self.skeleton = skeleton
        self.trauma = trauma_system

    def update(self):
        # 遍歷所有骨頭
        for bone in self.skeleton.bones.values():
            
            # --- 0. 檢查父節點狀態 (層級傳遞) ---
            # 如果父節點斷了(Severed)，自己也斷
            if bone.parent and bone.parent.is_severed:
                bone.is_severed = True
                continue
                
            # 如果父節點爛了(Broken)，自己也被迫癱瘓
            parent_is_broken = (bone.parent and bone.parent.is_broken)

            # --- 1. 獲取自身創傷狀態 ---
            part = None
            if bone.trauma_key and bone.trauma_key in self.trauma.parts:
                part = self.trauma.parts[bone.trauma_key]

            # --- 2. 判定斷裂 (Severed) ---
            # 自身物理斷裂
            if part and (part.is_severed or part.is_missing):
                bone.is_severed = True
                continue
            else:
                # 只有父節點沒斷，自己也沒斷，才是沒斷
                if not (bone.parent and bone.parent.is_severed):
                    bone.is_severed = False

            # --- 3. 判定爛肉/癱瘓 (Broken) ---
            # 條件：自身HP歸零 OR 父節點爛了
            is_self_destroyed = (part and part.is_destroyed)
            
            if is_self_destroyed or parent_is_broken:
                bone.is_broken = True
                # [3D 修正] 爛肉下垂邏輯
                # 在 bones_3d_logic 中，我們已經設置了 base_angle 讓骨骼默認下垂
                # 所以這裡只需要將動畫角度 (rx, ry, rz) 歸零，骨骼就會回到自然下垂狀態
                # 可以加一點點隨機噪聲模擬無力感
                bone.rx = 0.0
                bone.ry = 0.0
                bone.rz = 0.0
            else:
                bone.is_broken = False
