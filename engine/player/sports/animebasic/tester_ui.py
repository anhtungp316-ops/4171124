import arcade
import arcade.gui
from .tester_logic import ACTION_NAMES

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

class TesterUI:
    def __init__(self, window, logic):
        self.window = window
        self.logic = logic
        self.manager = arcade.gui.UIManager()
        self.manager.enable()
        
        self.part_texts = {}
        # 使用 x, y 参数避免 Arcade 3.0 报错
        self.feedback_text = arcade.Text("Ready.", x=220, y=SCREEN_HEIGHT - 40, color=arcade.color.YELLOW, font_size=14)
        self.info_text = arcade.Text("A/D: Rotate View | Click: Shoot | R: Reset", x=220, y=SCREEN_HEIGHT - 20, color=arcade.color.WHITE, font_size=12)
        
        self.cam_slider = None # 保存滑块引用以便同步

        self._init_status_labels()
        self.setup_ui()

    def setup_ui(self):
        root = arcade.gui.UIAnchorLayout()
        self.manager.add(root)
        
        # --- [新增] 顶部摄像机控制 ---
        h_box_cam = arcade.gui.UIBoxLayout(vertical=False, space_between=10)
        h_box_cam.add(arcade.gui.UILabel(text="Camera Angle:", font_size=12, text_color=arcade.color.WHITE))
        
        # 创建滑块 (-Pi 到 Pi)
        self.cam_slider = arcade.gui.UISlider(
            value=self.logic.skeleton.camera_yaw, 
            min_value=-3.14, max_value=3.14, 
            width=300, height=20
        )
        self.cam_slider.on_change = self.on_camera_yaw_change
        h_box_cam.add(self.cam_slider)
        
        # 锚定在顶部
        root.add(h_box_cam, anchor_x="center", anchor_y="top", align_y=-10)


        # --- 左侧动作按钮 (原有逻辑) ---
        v_box = arcade.gui.UIBoxLayout(vertical=True, space_between=5)
        
        rows = 8
        for r in range(rows):
            h_row = arcade.gui.UIBoxLayout(vertical=False, space_between=5)
            
            idx1 = r * 2
            if idx1 < len(ACTION_NAMES):
                btn1 = self._create_btn(ACTION_NAMES[idx1])
                h_row.add(btn1)
            
            idx2 = r * 2 + 1
            if idx2 < len(ACTION_NAMES):
                btn2 = self._create_btn(ACTION_NAMES[idx2])
                h_row.add(btn2)
                
            v_box.add(h_row)
            
        root.add(v_box, anchor_x="left", anchor_y="center", align_x=20)

    # [新增] 滑块回调
    def on_camera_yaw_change(self, event):
        self.logic.skeleton.camera_yaw = event.new_value

    def _create_btn(self, text):
        style = {
            "normal": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.WHITE, "bg_color": arcade.color.DARK_BLUE},
            "hover": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.WHITE, "bg_color": arcade.color.BLUE},
            "press": {"font_size": 10, "font_name": ("Arial",), "font_color": arcade.color.GRAY, "bg_color": arcade.color.NAVY_BLUE}
        }
        btn = arcade.gui.UIFlatButton(text=text, width=90, height=25, style=style)
        btn.on_click = self.make_play_callback(text)
        return btn

    def make_play_callback(self, action_name):
        def callback(event):
            msg = self.logic.play_animation(action_name)
            self.feedback_text.value = msg
        return callback

    def _init_status_labels(self):
        y = SCREEN_HEIGHT - 50
        for key in self.logic.trauma.parts.keys():
            self.part_texts[key] = arcade.Text(f"{key}: OK", x=SCREEN_WIDTH - 10, y=y, color=arcade.color.GREEN, font_size=10, anchor_x="right")
            y -= 15

    def update_status_text(self):
        # 1. 更新部位状态
        for key, part in self.logic.trauma.parts.items():
            if key not in self.part_texts: continue
            
            text_obj = self.part_texts[key]
            if part.current_hp < part.max_hp:
                status = "SEVERED" if part.is_severed else part.status_desc
                text_obj.value = f"{part.name}: {int(part.current_hp)} ({status})"
                text_obj.color = arcade.color.RED if part.is_severed else arcade.color.ORANGE
            else:
                text_obj.value = f"{part.name}: OK"
                text_obj.color = arcade.color.GREEN

        # 2. [新增] 同步键盘旋转到滑块 (防止滑块和实际角度不同步)
        if self.cam_slider:
            # 如果差异较大(说明是用键盘改的)，则更新滑块显示
            # 注意：为了避免死循环，这里不触发事件，或者依赖 Arcade 的底层处理
            # 简单的赋值通常会触发 on_change，但在 update 循环里可能导致抖动
            # 我们只在差异明显时更新
            current_yaw = self.logic.skeleton.camera_yaw
            if abs(self.cam_slider.value - current_yaw) > 0.01:
                self.cam_slider.value = current_yaw

    def draw(self):
        self.manager.draw()
        self.feedback_text.draw()
        self.info_text.draw()
        for t in self.part_texts.values():
            t.draw()
