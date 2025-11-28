import json
import os
import math

# 引用配置，确保计算一致
# 这里简单硬编码或从配置文件读取，保持 0.25 即可
GRID_SIZE = 0.25

class MapSerializer:
    """
    地图序列化器
    职责：将 MicroMapSystem 的数据保存到 json，或从 json 加载
    """
    
    # 指定存档文件夹
    SAVE_FOLDER = "editsave"
    
    @staticmethod
    def _get_file_path(filename):
        # 确保文件夹存在
        if not os.path.exists(MapSerializer.SAVE_FOLDER):
            os.makedirs(MapSerializer.SAVE_FOLDER)
        
        # 补全 .json 后缀
        if not filename.endswith(".json"):
            filename += ".json"
            
        return os.path.join(MapSerializer.SAVE_FOLDER, filename)

    @staticmethod
    def save_map(micro_system, filename="default_map"):
        """保存当前微观地图数据"""
        filepath = MapSerializer._get_file_path(filename)
        
        export_data = {
            "version": "1.0",
            "blocks": []
        }
        
        # 遍历所有障碍物
        # obstacles 字典格式: {(gx, gy): type_id}
        for (gx, gy), type_id in micro_system.obstacles.items():
            # 获取该位置的高度
            # 注意：obstacles 存的是网格索引，我们需要去 y_axis 获取高度
            # y_axis 内部存储也是 (gx, gy)，我们可以直接访问 height_map (如果是公开的)
            # 或者通过 get_height 接口 (需要转逻辑坐标)
            
            # 这里的逻辑坐标中心点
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
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2) # indent=2 方便人类阅读
            print(f"[System] 地图已保存至: {filepath} (共 {len(export_data['blocks'])} 个方块)")
            return True
        except Exception as e:
            print(f"[System] 保存失败: {e}")
            return False

    @staticmethod
    def load_map(micro_system, filename="default_map"):
        """加载地图数据到微观系统"""
        filepath = MapSerializer._get_file_path(filename)
        
        if not os.path.exists(filepath):
            print(f"[System] 找不到存档文件: {filepath}")
            return False
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 1. 清空当前地图
            # 我们需要手动清空 obstacles 和 y_axis
            micro_system.obstacles.clear()
            micro_system.y_axis.height_map.clear()
            
            # 2. 重建方块
            blocks = data.get("blocks", [])
            count = 0
            
            for b in blocks:
                gx = b["gx"]
                gy = b["gy"]
                h = b["h"]
                t = b.get("t", "wall")
                
                # 还原逻辑坐标 (place_obstacle 需要逻辑坐标)
                lx = gx * GRID_SIZE + (GRID_SIZE/2)
                ly = gy * GRID_SIZE + (GRID_SIZE/2)
                
                # 调用放置接口
                micro_system.place_obstacle(lx, ly, height=h, type_id=t)
                count += 1
                
            print(f"[System] 地图加载成功: {filepath} (恢复了 {count} 个方块)")
            return True
            
        except Exception as e:
            print(f"[System] 加载失败: {e}")
            return False
