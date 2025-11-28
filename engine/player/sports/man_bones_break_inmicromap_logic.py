import math

class LimbDropManager:
    """
    斷肢掉落管理器 (3D 適配版)
    職責：檢測骨骼斷裂瞬間，在微觀地圖生成對應的實體
    """
    def __init__(self, skeleton, micro_map_system):
        self.skeleton = skeleton
        self.micro_map = micro_map_system
        self.dropped_bones = set()

    # [修改] 這裡增加了 player_x 和 player_y 參數
    def update(self, player_x=0.0, player_y=0.0):
        """每幀調用，檢查是否有新斷裂"""
        
        for name, bone in self.skeleton.bones.items():
            
            if bone.is_severed and name not in self.dropped_bones:
                
                # 1. 標記為已掉落
                self.dropped_bones.add(name)
                
                # 2. 獲取掉落位置 (局部坐標 -> 世界坐標)
                # [核心修復] 加上玩家當前的地圖坐標
                drop_x = player_x + bone.world_start.x
                drop_y = player_y + bone.world_start.y
                
                # 兜底：如果骨骼坐標未初始化，直接使用玩家坐標
                if bone.world_start.x == 0 and bone.world_start.y == 0:
                    drop_x = player_x
                    drop_y = player_y

                # 3. 通知微觀地圖生成實體
                if self.micro_map:
                    # 增加一個 print 方便調試，確認真的有執行
                    print(f"[LimbDrop] 斷肢掉落: {name} @ ({drop_x:.1f}, {drop_y:.1f})")
                    self.micro_map.spawn_limb(drop_x, drop_y, name)
    
    def reset(self):
        self.dropped_bones.clear()
