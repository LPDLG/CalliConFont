import os
import shutil

# ===============================
# ⚙️ 配置参数区
# ===============================

# 根目录 (包含 test 文件夹的父目录)
# 假设你的目录结构是: calligraphy_new/test/train 和 calligraphy_new/test/test
BASE_ROOT = r"C:\Users\19774\Desktop\新建文件夹\Calligraphy_11\calligraphy_new"

# 源子目录名称
SOURCE_SUB_DIRS = ["train", "test"]

# 对应的标签文件名 (与上面的子目录一一对应)
# 格式: {子目录名: 标签文件名}
LABEL_FILES_MAP = {
    "train": "calligraphy_train.txt",
    "test": "calligraphy_test.txt"
}

# 目标输出根目录
TARGET_ROOT = "filtered_dataset"
TARGET_IMAGES_DIR = os.path.join(TARGET_ROOT, "images")
TARGET_LABEL_FILE = os.path.join(TARGET_ROOT, "calligraphy.txt")

# 【核心配置】你想挑选哪些字符？
# 方法1: 直接在这里修改列表
TARGET_CHARS_LIST = ['你', '好', '中', '国', '永', '乐']

# 方法2: 从文件读取 (如果文件存在，优先使用文件内容)
CHAR_LIST_FILE = r"wanted_chars.txt"

# ===============================
# 🛠️ 核心逻辑
# ===============================

def load_target_characters():
    """加载用户想要挑选的字符集合"""
    chars = set()
    
    # 优先尝试从文件读取
    if os.path.exists(CHAR_LIST_FILE):
        print(f"📄 正在从 {CHAR_LIST_FILE} 读取目标字符...")
        try:
            with open(CHAR_LIST_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    char = line.strip()
                    if char:
                        chars.add(char)
            if chars:
                return chars
        except Exception as e:
            print(f"⚠️ 读取字符文件失败: {e}")
    
    # 如果文件不存在或为空，使用默认列表
    print(f"ℹ️ 未找到 {CHAR_LIST_FILE}，使用代码默认列表: {TARGET_CHARS_LIST}")
    return set(TARGET_CHARS_LIST)

def process_dataset():
    # 1. 获取目标字符
    target_chars = load_target_characters()
    if not target_chars:
        print("❌ 没有指定任何目标字符，程序退出。")
        return

    print(f"🎯 目标字符集合 ({len(target_chars)}个): {target_chars}")
    print("-" * 30)

    # 数据结构：用于存储筛选结果
    # key: 文件夹名 (如 "01", "02")
    # value: list of tuples [(原始图片路径, 字符), ...]
    # 注意：这里先存原始路径，最后统一复制并重命名
    matched_data = {} 
    
    total_found = 0

    # 2. 遍历配置的每一个子目录 (train 和 test)
    for sub_dir, label_file_name in LABEL_FILES_MAP.items():
        current_data_root = os.path.join(BASE_ROOT, sub_dir)
        current_label_path = os.path.join(BASE_ROOT, label_file_name)
        
        print(f" 正在处理源目录: [{sub_dir}] -> 标签文件: {label_file_name}")
        
        if not os.path.exists(current_data_root):
            print(f"   ⚠️ 跳过: 目录不存在 -> {current_data_root}")
            continue
            
        if not os.path.exists(current_label_path):
            print(f"   ⚠️ 跳过: 标签文件不存在 -> {current_label_path}")
            continue
        
        # 解析当前标签文件
        count_in_this_file = 0
        with open(current_label_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    # 解析格式: "01,0001 你"
                    # 分割空格，左边是路径信息，右边是字符
                    parts = line.split(' ', 1)
                    if len(parts) != 2:
                        continue
                    
                    path_info, character = parts
                    character = character.strip()
                    
                    # 分割路径信息 "01,0001"
                    folder_name, img_name_no_ext = path_info.split(',', 1)
                    
                    # 核心判断：字符是否在目标列表中
                    if character in target_chars:
                        # 构建完整的源图片路径
                        src_img_path = os.path.join(current_data_root, folder_name, f"{img_name_no_ext}.jpg")
                        
                        # 验证图片是否存在 (防止标签有但图丢了的情况)
                        if not os.path.exists(src_img_path):
                            # print(f"   ⚠️ 图片不存在: {src_img_path}")
                            continue
                        
                        # 存入字典，按文件夹名归类
                        if folder_name not in matched_data:
                            matched_data[folder_name] = []
                        
                        matched_data[folder_name].append((src_img_path, character))
                        count_in_this_file += 1
                        total_found += 1
                        
                except Exception as e:
                    # 忽略格式错误的行
                    continue
        
        print(f"   ✅ 在 [{sub_dir}] 中找到 {count_in_this_file} 张匹配图片")

    if total_found == 0:
        print("\n❌ 未在任何目录下找到匹配目标字符的图片。")
        return

    print("-" * 30)
    print(f" 统计完成：共找到 {total_found} 张图片，涉及 {len(matched_data)} 个文件夹。")
    print(f"   文件夹列表: {sorted(matched_data.keys())}")
    print("🚀 开始合并复制文件并生成新标签...")

    # 3. 执行文件复制和生成新标签
    new_label_lines = []
    
    # 确保目标目录存在
    os.makedirs(TARGET_IMAGES_DIR, exist_ok=True)
    
    # 按文件夹名排序处理，保证输出有序
    sorted_folders = sorted(matched_data.keys())
    
    for folder_name in sorted_folders:
        items = matched_data[folder_name]
        
        # 目标子文件夹路径 (例如: filtered_dataset/images/01)
        dest_folder_path = os.path.join(TARGET_IMAGES_DIR, folder_name)
        os.makedirs(dest_folder_path, exist_ok=True)
        
        # 该文件夹内的图片计数器，从 1 开始
        counter = 1
        
        for src_path, character in items:
            # 生成新文件名 (4位数字)
            new_img_name = f"{counter:04d}"
            dest_img_path = os.path.join(dest_folder_path, f"{new_img_name}.jpg")
            
            # 复制文件
            shutil.copy2(src_path, dest_img_path)
            
            # 构建新标签行
            # 格式保持与原文件一致: "文件夹名，新图片名 字符"
            new_line = f"{folder_name},{new_img_name} {character}"
            new_label_lines.append(new_line)
            
            counter += 1

    # 4. 写入统一的标签文件
    with open(TARGET_LABEL_FILE, 'w', encoding='utf-8') as f:
        for line in new_label_lines:
            f.write(line + '\n')
    
    print("-" * 30)
    print(f"🎉 全部完成！")
    print(f"   📂 新图片目录: {os.path.abspath(TARGET_IMAGES_DIR)}")
    print(f"   📄 新标签文件: {os.path.abspath(TARGET_LABEL_FILE)}")
    print(f"   📝 标签总行数: {len(new_label_lines)}")

if __name__ == "__main__":
    # 检查根目录是否存在
    if not os.path.exists(BASE_ROOT):
        print(f"❌ 错误: 根目录 '{BASE_ROOT}' 不存在。\n请检查代码中的 BASE_ROOT 路径设置是否正确。\n当前脚本所在目录: {os.getcwd()}")
        print("\n预期目录结构示例:")
        print(f"  {BASE_ROOT}/train/calligraphy_train.txt")
        print(f"  {BASE_ROOT}/test/calligraphy_test.txt")
    else:
        process_dataset()