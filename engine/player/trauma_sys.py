"""
Trauma System Logic Module (trauma_sys)
负责处理：人体部位耐久、伤口、血液动力学、死亡判定、医疗急救。
无任何 GUI 依赖，纯数据驱动。
"""

# --- 配置参数 ---
BLOOD_RATIO_MALE = 80.0
BLOOD_RATIO_FEMALE = 70.0
BLOOD_REGEN_RATE = 2.0  # 每秒自然回血量 (ml/s)

# 部位配置
BODY_PARTS_CONFIG = {
    # 躯干
    'Chest':  {'name': '胸部', 'max': 200, 'min_limit': 50, 'vital': True},
    'Abd':    {'name': '腹部', 'max': 200, 'min_limit': 50, 'vital': True},
    'Pelvis': {'name': '盆腔', 'max': 200, 'min_limit': 50, 'vital': True},
    'Head':   {'name': '头部', 'max': 100, 'min_limit': 20, 'vital': True},
    'Neck':   {'name': '颈部', 'max': 100, 'min_limit': 0,  'vital': True},
    
    # 上肢 (大臂 -> 小臂 -> 手)
    'LArm':     {'name': '左大臂', 'max': 100, 'min_limit': -30, 'vital': False},
    'LForearm': {'name': '左小臂', 'max': 100, 'min_limit': -30, 'vital': False}, # [新增]
    'LHand':    {'name': '左手',   'max': 100, 'min_limit': -30, 'vital': False},
    
    'RArm':     {'name': '右大臂', 'max': 100, 'min_limit': -30, 'vital': False},
    'RForearm': {'name': '右小臂', 'max': 100, 'min_limit': -30, 'vital': False}, # [新增]
    'RHand':    {'name': '右手',   'max': 100, 'min_limit': -30, 'vital': False},
    
    # 下肢 (大腿 -> 小腿 -> 脚)
    'LThigh': {'name': '左大腿', 'max': 100, 'min_limit': -30, 'vital': False},
    'LCalf':  {'name': '左小腿', 'max': 100, 'min_limit': -30, 'vital': False},
    'LFoot':  {'name': '左脚',   'max': 100, 'min_limit': -30, 'vital': False},
    
    'RThigh': {'name': '右大腿', 'max': 100, 'min_limit': -30, 'vital': False},
    'RCalf':  {'name': '右小腿', 'max': 100, 'min_limit': -30, 'vital': False},
    'RFoot':  {'name': '右脚',   'max': 100, 'min_limit': -30, 'vital': False},
}

# 依赖链 (父 -> 子)
DEPENDENCY_MAP = [
    ('Neck', 'Head'), 
    # 上肢链条更新
    ('LArm', 'LForearm'), ('LForearm', 'LHand'),
    ('RArm', 'RForearm'), ('RForearm', 'RHand'),
    # 下肢链条
    ('LThigh', 'LCalf'), ('LCalf', 'LFoot'),
    ('RThigh', 'RCalf'), ('RCalf', 'RFoot')
]

# 流血等级规则 (损失耐久 -> 基础流速)
BLEED_RULES = [
    (60, 80.0, "动脉喷射"),
    (35, 8.0,  "静脉涌出"),
    (20, 2.0,  "渗血"),
    (0,  0.0,  "无流血")
]

class TraumaPart:
    def __init__(self, key):
        cfg = BODY_PARTS_CONFIG[key]
        self.key = key
        self.name = cfg['name']
        self.max_hp = cfg['max']
        self.min_limit = cfg['min_limit']
        self.is_vital = cfg['vital']
        
        # 动态状态
        self.current_hp = self.max_hp
        self.wounds = []      # 伤口列表 strings
        self.bleed_rate = 0.0 # 当前实际流速
        self.status_desc = "健康"
        
        # 标记位
        self.is_destroyed = False # 烂肉/残端
        self.is_severed = False   # 物理截断
        self.is_missing = False   # 离体(随父节点)
        
        # 医疗状态
        self.is_bandaged = False      # 已包扎
        self.has_tourniquet = False   # 已上止血带 (仅四肢有效)

    def to_dict(self):
        """序列化输出"""
        return {
            "key": self.key,
            "name": self.name,
            "hp": self.current_hp,
            "max_hp": self.max_hp,
            "bleed_rate": round(self.bleed_rate, 2),
            "status": self.status_desc,
            "wounds": self.wounds[-3:], # 只返回最近3个伤口
            "flags": {
                "severed": self.is_severed,
                "missing": self.is_missing,
                "destroyed": self.is_destroyed,
                "bandaged": self.is_bandaged,
                "tourniquet": self.has_tourniquet
            }
        }

    def take_damage(self, amount, w_type):
        if self.is_missing: return
        
        self.current_hp -= amount
        self.wounds.append(f"{w_type}(-{int(amount)})")
        if self.is_bandaged:
            self.is_bandaged = False
            self.wounds.append("包扎破裂")
        
        self._recalc_base_status()

    def apply_medical(self, action):
        if self.is_missing: return "部位不存在"
        
        if action == 'bandage':
            self.is_bandaged = True
            return "包扎完成"
        elif action == 'tourniquet':
            if self.is_vital: return "无法在此部位使用止血带"
            self.has_tourniquet = not self.has_tourniquet
            return "止血带状态切换"
        return "未知操作"

    def _recalc_base_status(self):
        if self.is_missing:
            self.bleed_rate = 0.0
            self.status_desc = "已丢失"
            return

        if self.is_vital:
            loss = self.max_hp - self.current_hp
            if self.current_hp < self.min_limit:
                self.status_desc = "不可逆损毁(衰竭)"
                self.bleed_rate = 50.0
            else:
                self._calc_bleed_from_loss(loss)
            return

        if self.current_hp <= self.min_limit:
            self.is_severed = True
            self.is_destroyed = True
            self.current_hp = 0
            self.bleed_rate = 120.0
            self.status_desc = "截断(残端)"
            return
        
        if self.current_hp <= 0:
            self.is_destroyed = True
            self.is_severed = False
            self.bleed_rate = 80.0
            self.status_desc = "完全损毁(烂肉)"
            return
            
        self.is_destroyed = False
        self.is_severed = False
        loss = self.max_hp - self.current_hp
        self._calc_bleed_from_loss(loss)

    def _calc_bleed_from_loss(self, loss):
        rate = 0.0
        desc = "健康"
        for thresh, val, txt in BLEED_RULES:
            if loss >= thresh:
                rate = val
                desc = txt
                break
        self.bleed_rate = rate
        self.status_desc = desc
        
        if self.is_bandaged:
            self.bleed_rate *= 0.1
            self.status_desc += "(已包扎)"
        
        if self.has_tourniquet:
            self.bleed_rate = 0.0
            self.status_desc += "(止血带)"

class TraumaSystem:
    def __init__(self, weight=70.0, gender="Male"):
        self.parts = {k: TraumaPart(k) for k in BODY_PARTS_CONFIG.keys()}
        self.weight = weight
        self.gender = gender
        self.total_blood_max = 0
        self.current_blood = 0
        self.is_dead = False
        self.death_reason = ""
        
        ratio = BLOOD_RATIO_MALE if gender == "Male" else BLOOD_RATIO_FEMALE
        self.total_blood_max = weight * ratio
        self.current_blood = self.total_blood_max

    def apply_damage(self, part_key, amount, damage_type="惯性伤"):
        if self.is_dead or part_key not in self.parts: return
        self.parts[part_key].take_damage(amount, damage_type)
        self._update_hemodynamics()
        self._check_death()

    def apply_treatment(self, part_key, action_type):
        if self.is_dead or part_key not in self.parts: return "无效目标"
        result = self.parts[part_key].apply_medical(action_type)
        self._update_hemodynamics()
        return result

    def tick(self, delta_time_sec):
        if self.is_dead: return
        self._update_hemodynamics()
        self._apply_ischemia(delta_time_sec)
        
        total_bleed_rate = sum(p.bleed_rate for p in self.parts.values())
        loss = total_bleed_rate * delta_time_sec
        self.current_blood -= loss
        
        if self.current_blood > 0:
            self.current_blood += BLOOD_REGEN_RATE * delta_time_sec
        
        if self.current_blood > self.total_blood_max:
            self.current_blood = self.total_blood_max
        if self.current_blood < 0:
            self.current_blood = 0
        self._check_death()

    def get_snapshot(self):
        return {
            "is_dead": self.is_dead,
            "death_reason": self.death_reason,
            "blood": {
                "current": int(self.current_blood),
                "max": int(self.total_blood_max),
                "percent": round(self.current_blood / self.total_blood_max, 2)
            },
            "parts": {k: p.to_dict() for k, p in self.parts.items()}
        }

    def _update_hemodynamics(self):
        has_change = True
        while has_change:
            has_change = False
            for parent_key, child_key in DEPENDENCY_MAP:
                parent = self.parts[parent_key]
                child = self.parts[child_key]
                
                parent_gone = parent.is_severed or parent.is_missing
                if parent_gone and not child.is_missing:
                    child.is_missing = True
                    child.current_hp = 0
                    child.bleed_rate = 0.0
                    child.status_desc = f"随 {parent.name} 丢失"
                    has_change = True
                
                is_blocked = (parent.bleed_rate >= 60.0) or parent.has_tourniquet
                if not child.is_missing and is_blocked:
                    if child.bleed_rate > 8.0:
                        child.bleed_rate = 8.0
                        if "失压" not in child.status_desc:
                            child.status_desc += " (失压)"

    def _apply_ischemia(self, dt):
        neck = self.parts['Neck']
        head = self.parts['Head']
        neck_fail = (neck.bleed_rate >= 60.0) or neck.is_destroyed or neck.is_missing
        
        if neck_fail and not head.is_missing:
            dmg = 1.0 * dt
            head.current_hp -= dmg
            if head.current_hp < head.min_limit:
                head._recalc_base_status()
            if int(head.current_hp) % 5 == 0 and not head.wounds[-1:].count("缺血坏死"):
                 head.wounds.append("缺血坏死")

    def _check_death(self):
        for p in self.parts.values():
            if p.is_vital and p.current_hp < p.min_limit:
                self.is_dead = True
                self.death_reason = f"{p.name} 机能停止 (衰竭)"
                return
        if self.current_blood < (self.total_blood_max * 0.5):
            self.is_dead = True
            self.death_reason = "失血性休克"
