import json
import os
import shutil

# 引用配置 (为了计算一致性)
GRID_SIZE = 0.25

class MicroSaveController:
    """
    微观地图自动存档控制器
    职责：
    1. 根据 (Row, Col) 和 (Type) 生成唯一存档路径。
    2. 切换区块时，自动保存旧区块数据。
    3. 进入新区块时，尝试加载存档；如果没有，则清空地图。
    """
    
    # 基础路径：engine/editsave/micromapsave/
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    @staticmethod
    def get_save_path(sector_r, sector_c, block_type):
        """
        生成存档文件路径
        例如: engine/editsave/micromapsave/city/3_3.json
        """
        # 确保类型文件夹存在 (容错)
        type_dir = os.path.join(MicroSaveController.BASE_DIR, block_type.lower())
        if not os.path.exists(type_dir):
            os.makedirs(type_dir)
            
        filename = f"{sector_r}_{sector_c}.json"
        return os.path.join(type_dir, filename)

    @staticmethod
    def save_sector(micro_system, sector_r, sector_c, block_type):
        """
        [核心] 保存指定区块的数据
        """
        filepath = MicroSaveController.get_save_path(sector_r, sector_c, block_type)
        
        export_data = {
            "sector": (sector_r, sector_c),
            "type": block_type,
            "blocks": []
        }
        
        # 遍历物理层的所有障碍物
        count = 0
        for (gx, gy), type_id in micro_system.obstacles.items():
            # 换算逻辑坐标查询高度
            lx = gx * GRID_SIZE + (GRID_SIZE/2)
            ly = gy * GRID_SIZE + (GRID_SIZE/2)
            
            height = micro_system.y_axis.get_height(lx, ly)
            
            if height > 0:
                block_data = {
                    "gx": gx,
                    "gy": gy,
                    "h": height,
                    "t": type_id
                }
                export_data["blocks"].append(block_data)
                count += 1
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f)
            print(f"[AutoSave] 已保存区块 ({sector_r},{sector_c}) [{block_type}] - {count} 个方块")
            return True
        except Exception as e:
            print(f"[AutoSave] 保存失败: {e}")
            return False

    @staticmethod
    def load_sector(micro_system, sector_r, sector_c, block_type):
        """
        [核心] 加载指定区块的数据 (如果没有存档则清空)
        """
        filepath = MicroSaveController.get_save_path(sector_r, sector_c, block_type)
        
        # 1. 先清空当前内存中的微观地图 (无论是否有存档，都要先清空旧的)
        micro_system.obstacles.clear()
        micro_system.y_axis.height_map.clear()
        
        # 2. 检查是否有存档文件
        if not os.path.exists(filepath):
            print(f"[AutoLoad] 区块 ({sector_r},{sector_c}) 无存档，已初始化为空白。")
            return False # 没存档，也是一种成功（加载了空白）
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            blocks = data.get("blocks", [])
            count = 0
            
            for b in blocks:
                gx = b["gx"]
                gy = b["gy"]
                h = b["h"]
                t = b.get("t", "wall")
                
                # 还原逻辑坐标并放置
                lx = gx * GRID_SIZE + (GRID_SIZE/2)
                ly = gy * GRID_SIZE + (GRID_SIZE/2)
                micro_system.place_obstacle(lx, ly, height=h, type_id=t)
                count += 1
                
            print(f"[AutoLoad] 已加载区块 ({sector_r},{sector_c}) - {count} 个方块")
            return True
            
        except Exception as e:
            print(f"[AutoLoad] 加载异常: {e}")
            return False
