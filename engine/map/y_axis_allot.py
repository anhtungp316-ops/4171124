import math

# 配置
GRID_SIZE = 0.25 # 精度

class YAxisEditor:
    """
    Y轴高度编辑器 (Voxel Editor)
    职责：管理编辑层级(Layer)，执行高度累加和支撑规则
    """
    def __init__(self):
        # 当前编辑层级 (米)
        # 0.0 代表地表
        self.current_layer = 0.0 

    def change_layer(self, delta_steps):
        """
        修改编辑层级
        :param delta_steps: +1 (升高) 或 -1 (降低)
        """
        new_layer = self.current_layer + (delta_steps * GRID_SIZE)
        # 限制最低为 0
        if new_layer < 0:
            new_layer = 0.0
        self.current_layer = round(new_layer, 2) # 保持精度整洁

    def handle_click(self, lx, ly, micro_system, is_remove=False):
        """
        处理点击事件
        :param lx, ly: 逻辑坐标 (米)
        :param micro_system: MicroMapSystem 实例 (用于读取/写入数据)
        :param is_remove: 是否是删除操作 (右键)
        """
        # 1. 获取该位置当前的高度
        # 注意：我们需要访问 y_axis 系统来获取精确高度
        current_h = micro_system.y_axis.get_height(lx, ly)
        
        # 对齐到最近的 0.25 网格
        current_h = round(current_h / GRID_SIZE) * GRID_SIZE

        if is_remove:
            # --- 删除模式 ---
            # 只有当存在物体时才删除
            if current_h > 0:
                new_h = max(0.0, current_h - GRID_SIZE)
                # 更新物理和视觉
                if new_h == 0:
                    micro_system.remove_obstacle(lx, ly)
                else:
                    micro_system.place_obstacle(lx, ly, height=new_h)
            return True

        else:
            # --- 建造模式 (累加) ---
            
            # 规则 A: 编辑层级必须匹配当前高度
            # 也就是说，如果当前地面是 0m，你的层级必须是 0m 才能造出 0.25m 的块
            # 如果当前柱子高 1.0m，你的层级必须是 1.0m 才能往上叠
            if abs(current_h - self.current_layer) < 0.01:
                new_h = current_h + GRID_SIZE
                micro_system.place_obstacle(lx, ly, height=new_h)
                print(f"[Editor] 堆叠成功: {current_h}m -> {new_h}m")
                return True
            else:
                # 规则 B: "下方必须存在实体" (如果当前层级 > 实际高度，说明悬空了)
                if self.current_layer > current_h:
                    print(f"[Editor] 错误: 悬空建造! 当前高度 {current_h}m < 编辑层级 {self.current_layer}m")
                # 规则 C: 如果当前层级 < 实际高度，说明想在柱子内部造东西，忽略或覆盖
                else:
                    print(f"[Editor] 提示: 请切换到 {current_h}m 层级继续堆叠")
                return False
