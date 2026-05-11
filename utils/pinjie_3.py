#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
书法字符图片拼接工具 (最终汇总版)
功能：
1. 根据短句拼接图片
2. 每个风格子文件夹内，图片从 0 开始重新编号 (0.jpg, 1.jpg...)
3. 【修改】生成唯一的汇总标签文件 labels.txt (不再区分 train/test)
   格式：风格号，新序号 内容 (例：01,0 你好朋友)
"""

import os
from PIL import Image
from typing import Dict, List, Tuple, Optional


class CalligraphyStitcher:
    """书法字符拼接器"""
    
    def __init__(self, base_dir: str = "calligraphy_new"):
        self.base_dir = base_dir
        self.train_dir = os.path.join(base_dir, "train")
        self.test_dir = os.path.join(base_dir, "test")
        self.train_label_file = os.path.join(base_dir, "calligraphy_train.txt")
        self.test_label_file = os.path.join(base_dir, "calligraphy_test.txt")
        
        # 映射结构：{风格号: {字符: [(原序号，原路径), ...]}}
        self.train_mapping: Dict[str, Dict[str, List[Tuple[str, str]]]] = {}
        self.test_mapping: Dict[str, Dict[str, List[Tuple[str, str]]]] = {}
        
        # 风格列表 01-11
        self.styles = [f"{i:02d}" for i in range(1, 12)]
        
        # 用于记录每个风格当前已经生成了多少张图片 (用于重命名)
        # 结构：{ "train": {"01": 0...}, "test": {"01": 0...} }
        # 注意：虽然标签合并了，但图片是存在不同文件夹的，所以计数器仍需分开，
        # 否则 test/01/0.jpg 会覆盖 train/01/0.jpg (如果路径相同)，但这里路径不同，所以逻辑不变。
        self.counters = {
            "train": {style: 0 for style in self.styles},
            "test": {style: 0 for style in self.styles}
        }
        
        # 【修改】统一缓存所有标签行，不再分 train/test
        self.all_pending_labels = []

    def parse_label_file(self, label_file: str, is_train: bool = True) -> Dict[str, Dict[str, List[Tuple[str, str]]]]:
        mapping = {}
        if not os.path.exists(label_file):
            print(f"警告：标签文件不存在 {label_file}")
            return mapping
        
        with open(label_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    style_part, char_part = line.split(',', 1)
                    style = style_part.strip()
                    img_num, character = char_part.split(' ', 1)
                    img_num = img_num.strip()
                    character = character.strip()
                    
                    if is_train:
                        img_path = os.path.join(self.train_dir, style, f"{img_num}.jpg")
                    else:
                        img_path = os.path.join(self.test_dir, style, f"{img_num}.jpg")
                    
                    if style not in mapping:
                        mapping[style] = {}
                    if character not in mapping[style]:
                        mapping[style][character] = []
                    
                    mapping[style][character].append((img_num, img_path))
                except Exception as e:
                    print(f"解析行出错 '{line}': {e}")
                    continue
        return mapping
    
    def load_labels(self):
        print("正在加载原始标签文件...")
        self.train_mapping = self.parse_label_file(self.train_label_file, is_train=True)
        self.test_mapping = self.parse_label_file(self.test_label_file, is_train=False)
        
        t_count = sum(len(chars) for chars in self.train_mapping.values())
        te_count = sum(len(chars) for chars in self.test_mapping.values())
        print(f"  训练集字符映射数：{t_count}")
        print(f"  测试集字符映射数：{te_count}")
        print("  加载完毕。\n")
    
    def find_character_images(self, text: str, style: str, is_train: bool = True) -> List[Optional[Tuple[str, str]]]:
        mapping = self.train_mapping if is_train else self.test_mapping
        image_info_list = []
        
        if style not in mapping:
            return [None] * len(text)
        
        for char in text:
            if char in mapping[style] and len(mapping[style][char]) > 0:
                image_info_list.append(mapping[style][char][0])
            else:
                return [None] * len(text) 
        return image_info_list
    
    def stitch_images(self, image_info_list: List[Tuple[str, str]], output_path: str, 
                      gap: int = 0, bg_color: Tuple[int, int, int] = (255, 255, 255)):
        images = []
        max_height = 0
        total_width = 0
        
        for img_num, path in image_info_list:
            if not os.path.exists(path):
                return False
            try:
                img = Image.open(path)
                images.append(img)
                max_height = max(max_height, img.height)
                total_width += img.width
            except Exception as e:
                print(f"打开图片失败 {path}: {e}")
                return False
        
        if not images:
            return False
        
        total_width += gap * (len(images) - 1)
        result = Image.new('RGB', (total_width, max_height), bg_color)
        
        current_x = 0
        for img in images:
            y_offset = (max_height - img.height) // 2
            result.paste(img, (current_x, y_offset))
            current_x += img.width + gap
        
        result.save(output_path)
        
        for img in images:
            img.close()
        result.close()
        return True
    
    def process_sentence(self, sentence: str, output_base: str = "output", gap: int = 0):
        for style in self.styles:
            for is_train, dataset_name in [(True, "train"), (False, "test")]:
                image_info_list = self.find_character_images(sentence, style, is_train)
                
                if None in image_info_list or len(image_info_list) == 0:
                    continue
                
                # 准备输出目录 (train/01 或 test/01)
                output_dir = os.path.join(output_base, dataset_name, style)
                os.makedirs(output_dir, exist_ok=True)
                
                # 获取当前风格的新序号
                current_index = self.counters[dataset_name][style]
                
                # 构建新文件名
                new_filename = f"{current_index}.jpg"
                output_path = os.path.join(output_dir, new_filename)
                
                if self.stitch_images(image_info_list, output_path, gap):
                    # 【修改】统一添加到总列表，不区分数据集
                    # 格式：风格号，序号 内容
                    # 注意：这里的序号是对应各自文件夹 (train/style 或 test/style) 下的序号
                    label_line = f"{style},{current_index} {sentence}"
                    self.all_pending_labels.append(label_line)
                    
                    # 计数器自增
                    self.counters[dataset_name][style] += 1

    def process_multiple_sentences(self, sentences: List[str], output_base: str = "output", gap: int = 0):
        print(f"🚀 开始处理 {len(sentences)} 个短句...")
        
        for i, sentence in enumerate(sentences, 1):
            print(f"[{i}/{len(sentences)}] 处理：{sentence}")
            self.process_sentence(sentence, output_base, gap)
        
        self._save_unified_labels(output_base)

    def _save_unified_labels(self, output_base: str):
        """将缓存的所有标签一次性写入唯一的 labels.txt"""
        print("\n💾 正在生成统一标签文件 labels.txt ...")
        
        label_file_path = os.path.join(output_base, "labels.txt")
        
        if not self.all_pending_labels:
            print("  ⚠️ 没有生成任何标签")
            return
        
        try:
            with open(label_file_path, 'w', encoding='utf-8') as f:
                for line in self.all_pending_labels:
                    f.write(line + "\n")
            
            print(f"  ✅ 已生成：{label_file_path}")
            print(f"  📊 总条目数：{len(self.all_pending_labels)} 条")
            
            # 打印前几行示例
            print("  📄 文件前 5 行预览：")
            for line in self.all_pending_labels[:5]:
                print(f"     {line}")
            if len(self.all_pending_labels) > 5:
                print("     ...")
                
        except Exception as e:
            print(f"  ❌ 写入失败：{e}")

def main():
    # 配置路径
    base_dir = r"C:\Users\19774\Desktop\新建文件夹\Calligraphy_11\calligraphy_new"
    output_base = "stitched_output_final" 
    
    stitcher = CalligraphyStitcher(base_dir=base_dir)
    stitcher.load_labels()
    
    sentences = ['逸趣横生', '夕阳西下几时回', '前途无量', '无赫赫之功', '俗不可耐', '尧王饼', '各行其是', '以身殉职', '牛骨', '菱角', '落地生根', '猖獗一时', '可以言论者', '河东狮吼', '豆沙锅饼', '舜之为臣也', '戒骄戒躁', '善人为邦百年', '如婴儿之未孩', '猪油夹沙球', '买山终待老山间', '不见高人王右丞', '葡萄雪鸡', '炝莲白卷', '爱汝玉山草堂静', '百花生日', '映我绯衫浑不见', '烩酸蕾', '五香酱鸡', '鲫鱼汆白玉', '当有来者知', '拒人于千里之外', '鱼肉乡里', '麻仁酥', '凤穿金衣', '仙人骑白鹿', '陆记烫面炸糕', '大业年中炀天子', '使我介然有知', '遇人不淑', '外柔内刚', '杂乱无章', '十八街麻花', '红白喜事', '暂忘设醴抽身去', '沅有芷兮澧有兰', '暧昧不明', '绿杨巷陌秋风起', '春风花草香', '下悯万民疮', '漏网之鱼', '江山重叠倍销魂', '竹喧归浣女', '若有所悟', '莳萝芦笋三文鱼面', '忍剪凌云一寸心', '眼肉', '松鹤延年', '酱肉丝', '凭轩涕泗流', '老校于君合先退', '羊肠小道', '烈士暮年', '木耳圪贝', '自命不凡', '今之学者为人', '四十明朝过', '事出有因', '东郭先生', '得鱼笑寄情相亲', '豆豉烧中段', '扫地出门', '鲑鱼奶油冻', '儿童相唤踏春阳', '烤扁担肉', '青眼望中穿', '香露苹果', '宛马至今来', '今日得宽馀', '匹夫有责', '心有灵犀一点通', '李咸饼', '曲江池畔杏园边', '必世而后仁', '永生永世', '先帝创业未半', '白发苍苍', '千层馒头', '淮杞炖羊肉', '风翻白浪花千片', '不假思索', '闻过则喜', '寸土不让', '非为织作迟', '药到病除', '高秋爽气相鲜新', '豆荚圆且小', '一句十回吟', '青青园中葵', '一篓油水饺', '天长日久', '你追我赶', '良璞含章久', '亦复如是', '醉蚌肉', '枣沫糊', '鼎湖山茶饼', '眼疾手快', '无为在歧路', '无所不及', '秋高山色青如染', '后生小子', '兄弟阋墙', '是则可忧也', '侮圣人之言', '君子以文会友', '青城苦丁茶', '纵横天下', '摘来正带凌晨露', '油炸螺丝糕', '沙县馄饨', '我轻轻的招手', '救民于水火', '爆炒鳝片', '自由放任', '一清二白', '三年陈花雕酒', '告归常局促', '棋高一着', '明月易低人易散', '鸡汁锅贴', '博采众议', '糟粕所传非粹美', '待到山花烂漫时', '破口大骂', '回首是平芜', '再造之恩', '老子英雄儿好汉', '殷礼吾能言之', '怿味胡豆', '核桃粘', '缯絮足御寒', '市井十洲人', '昏昏沉沉', '土豆排骨汤', '三分天下有其二', '地利人和', '波平浪静', '犬上阶眠知地湿', '不可以久处约', '西瓜奶酪', '糖芋头', '巧克力', '勋业安能保不磨', '比翼连枝当日愿', '残渣余孽', '楼观沧海日', '三十年来梦一场', '罄竹难书', '油焖鲜蘑', '黄沙百战穿金甲', '黄米油糕', '斑驳陆离', '回味无穷', '三花酒', '呈祥势可嘉', '转面', '适逢其会', '禹思天下有溺者', '百年难遇', '一笔勾销', '囫囵吞枣', '城隍庙五香豆', '妖言惑众', '陶然共忘机', '露寒人远鸡相应', '不胫而走', '已讶衾枕冷', '三年不为乐', '众叛亲离', '诡谲多变', '马上相逢无纸笔', '秦晋之好', '遇物难可歇', '无忧无虑', '君乐', '嘤其鸣矣', '枇杷肝', '朱樱斗帐掩流苏', '有机可乘', '百果提浆饼', '抹茶慕斯', '扬州市里商人女', '非德也而可长久者', '人间望玉钩', '白啤酒', '乐而忘返', '吉星高照', '激浊扬清', '油炸牛皮', '艺术糕团', '双飞西园草', '如之何其废之', '千片赤英霞烂烂', '长歌怀采薇', '欲上青天揽明月', '果酱白蜂糕', '开筵近鸟巢', '遥遥在望', '共占少微星', '甘麦红枣汤', '故多能鄙事', '生灵涂炭', '多少楼台烟雨中', '鲜虾鸡蛋卷', '柯叶多蒙笼', '杂七杂八', '白记水饺', '荷花酥', '何不策高足', '莲花始信两飞峰', '弱者道之用', '功亏一篑', '江山如画', '短笛横吹隔陇闻', '袜底酥', '于今为烈', '未坐将军树', '太岁头上动土', '管却自家身与心', '一年居梓州', '淡乎其无味', '也从江槛落风湍', '苍然玉一堆', '不以礼节之', '粗制滥造', '今之成人者何必然', '红枣茯苓粥', '百合糯米粥', '重操旧业', '随心所欲', '白云山头云欲立', '樊记肉加馍', '上海炸猪排', '未必为其服也', '秀野踏青来不定', '五月天山雪', '云起太华山', '泥融飞燕子', '岭南万户皆春色', '其次不辱理色', '面皮', '拙诗在壁无人爱', '半江瑟瑟半江红', '左思右想', '人言可畏', '中间小谢又清发', '或五十步而后止', '三三两两', '孔丘盗跖俱尘埃', '以防万一', '弥天大祸', '孔孟之道', '温情脉脉', '后不见来者', '谁敢横刀立马', '力去陈言夸末俗', '夏木阴阴正可人', '红烧鮰鱼', '增稠剂', '钟鸣鼎食', '循序而渐进', '不以舜之所以事尧事君', '红薯粉丝', '酥油太花盏', '毁誉不一', '杜称奇火烧', '水天一色', '茶汤', '香罗叠雪轻', '丁酸苄酯', '山昏塞日斜', '有隙可乘', '济南名士知多少', '特异阳台云', '雨横风狂三月暮', '龙眼甜烧白', '浩然天地间', '郁郁葱葱佳气浮', '三跪九叩', '对羟基苯甲酸丙酯钠', '走马川行奉送出师西征', '一语不发', '花卷', '只几个石头磨过', '一山飞峙大江边', '九天阊阖开宫殿', '镇宁波波糖', '蓬莱米', '指名道姓', '怜君如弟兄', '落月满屋梁', '欲取鸣琴弹', '干炒牛肉丝', '探古穷至妙', '投我以木李', '淮杞鸡脚响螺汤', '不可思议', '果肉', '权倾天下', '酸奶戚风', '九月寒砧催木叶', '身价百倍', '禄在其中矣', '外强中干', '醉时吐出胸中墨', '要自拨其根', '一言中的', '东飞伯劳西飞燕', '青女素娥俱耐冷', '难言之隐', '江城五月落梅花', '京式月饼', '党同伐异', '不知所言', '表里俱澄澈', '百年好合', '落花踏尽游何处', '万古长存', '未解庄生天籁', '炖口蘑龙凤珠', '不觉春已深', '不足以为士矣', '草率从事', '吹糠见米', '幸分苍翠拂波涛', '鸳鸯夹心饼', '三七蒸鸡', '伤心秦汉经行处', '鸡丝燕窝', '予观夫巴陵胜状', '一夜征人尽望乡', '田连阡陌', '精妙绝伦', '南乳小排', '鮰鱼肚片', '古劳银针', '黑白分明', '人籁则比竹是已', '卤鸭翅', '挪威水果布丁', '吾不复梦见周公', '低头一拜屠羊说', '乘热打铁', '雪压低还举', '令行禁止', '徙倚望沧海', '壶关羊汤', '双椒烘蛋', '丝路春', '风吹草低见牛羊', '鸡豆冰粉', '不时之需', '自爱名山入剡中', '清炖姜归羊肉汤', '免使牵人虚魂乱', '西米银耳羹', '白扒广肚', '春风雨露', '可以赋新诗', '不趁青梅尝煮酒', '俸钱万六千', '渺沧海之一粟', '冥冥细雨来', '洁身自爱', '恬不知耻', '深恶痛疾', '海带排骨汤', '我见常再拜', '在天愿作比翼鸟', '四足无一蹶', '酱汁排骨', '酸辣臊子蹄筋', '威武不能屈', '御菜五品', '尽日坐复卧', '别梦依稀咒逝川', '丁香榄', '下回分解', '燕子不归春事晚', '披坚执锐', '燕瘦环肥', '微雨燕双飞', '杨柳轻飏直上重霄九', '大儿锄豆溪东', '无言谁会凭阑意', '不用清明兼上巳', '养生汤', '宋元君闻之', '年逾花甲', '中庭月色正清明', '西湖牛肉羹', '天得一以清', '视死如归', '金瓜芋泥', '谁是谁非', '孔子辞以疾', '王侯将相', '避难就易', '泪亦不能为之堕', '童孙未解供耕织', '更无豪杰怕熊罴', '人间天上', '黄花不负秋', '如花似玉', '先王之道斯为美', '身病不能拜', '美人一笑褰珠箔', '鸡丝米粉', '丙酸苄酯', '一声何满子', '传道东柯谷', '妇女无所幸', '而唯蜩翼之知', '东拉西扯', '清蒸鲻鱼', '与朱元思书', '无以知人也', '夏礼吾能言之', '算人间知己吾和汝', '道固不小行', '则民莫敢不服', '日暮汉宫传蜡烛', '闲坐夜明月', '看万山红遍', '凉拌鱼腥草', '望涔阳兮极浦', '布朗族菜', '三顾频烦天下计', '最是橙黄橘绿时', '且将新火试新茶', '广裁衫袖长制裙', '试问卷帘人', '李径独来数', '非此即彼', '凤尾吐司虾片', '黑松沙士', '番茄炒鸡蛋', '清炖甲鱼', '清炸鹌鹑', '贾家灌汤包', '伦教糕', '悄悄的我走了', '槎牙乱峰合', '醉杀洞庭秋', '仿膳饽饽', '明珠暗投', '不思得岸各休去', '前船抢水已得标', '多事之秋', '和柳亚子先生', '酒酿', '自种黄桑三百尺', '唇亡齿寒', '纤手搓来玉数寻', '纸上得来终觉浅', '小时了了', '晒青毛茶', '隐隐约约', '犹豫不决', '纤纤素手如霜雪', '长恨此身非我有', '江上数峰青', '门人厚葬之', '名酒来清江', '清凉漱口剂', '实迷途其未远', '而束君归赵矣', '马前泼水', '橘红糕', '临深履薄', '蛟龙得雨鬐鬣动', '喷薄欲出', '故乡今夜思千里', '而不见舆薪', '荆门九派通', '亦不可行也', '泸州老窖', '无头无尾', '利牵名惹逡巡过', '不以文害辞', '极目楚天舒', '四时之景不同', '付之一炬', '粉丝焗膏蟹', '肯将衰朽惜残年', '不劳而获', '硬蛋糕', '千门万户曈曈日']
    
    stitcher.process_multiple_sentences(
        sentences=sentences,
        output_base=output_base,
        gap=0
    )
    
    print("\n" + "="*50)
    print("✅ 全部完成！")
    print("="*50)
    print(f"输出目录：{os.path.abspath(output_base)}")
    print("\n目录结构：")
    print(f"  {output_base}/")
    print(f"    ├── train/")
    print(f"    │   ├── 01/ (0.jpg, 1.jpg...)")
    print(f"    │   └── ...")
    print(f"    ├── test/")
    print(f"    │   ├── 01/ (0.jpg, 1.jpg...)")
    print(f"    │   └── ...")
    print(f"    └── labels.txt  <-- 唯一标签文件 (包含 train 和 test)")
    print("\n标签格式说明：")
    print("  01,0 你好中国  -> 代表 train/01/0.jpg 或 test/01/0.jpg (需结合文件夹路径看)")
    print("  注意：由于 train 和 test 物理隔离，相同的 '01,0' 在不同文件夹下指代不同图片，这是正常的。")

if __name__ == "__main__":
    main()