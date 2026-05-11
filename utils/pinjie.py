import os
from PIL import Image
import random
import math
from itertools import combinations

def resize_image_to_height(img, target_height=32):
    """
    将图片等比例缩放到指定高度
    
    Args:
        img: PIL Image对象
        target_height: 目标高度
    
    Returns:
        缩放后的PIL Image对象
    """
    # 计算等比例缩放后的宽度
    original_width, original_height = img.size
    scale_ratio = target_height / original_height
    new_width = int(original_width * scale_ratio)
    
    # 缩放图片
    resized_img = img.resize((new_width, target_height), Image.Resampling.LANCZOS)
    return resized_img

def generate_all_combinations(images, min_images=2, max_images=5):
    """
    生成所有可能的图片组合
    
    Args:
        images: 图片列表
        min_images: 最少图片数
        max_images: 最多图片数
    
    Returns:
        所有可能的组合列表
    """
    all_combinations = []
    
    # 生成从min_images到max_images的所有组合
    for k in range(min_images, min(max_images, len(images)) + 1):
        # 使用combinations生成所有可能的组合
        for combo in combinations(images, k):
            all_combinations.append(list(combo))
    
    return all_combinations

def create_concatenated_images_batch(imgs_folder='imgs', label_file='labels.txt', 
                                    output_folder='new_imgs', target_height=32,
                                    min_images=2, max_images=5, total_images=500):
    """
    在每个子文件夹中生成指定数量的拼接图片
    
    Args:
        imgs_folder: 原始图片文件夹路径
        label_file: 标签文件路径
        output_folder: 输出文件夹路径
        target_height: 目标高度（像素）
        min_images: 每组最少图片数量
        max_images: 每组最多图片数量
        total_images: 每个子文件夹要生成的拼接图片总数
    """
    
    # 读取标签文件，建立映射关系
    label_mapping = {}
    with open(label_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                folder_img, char = line.split(' ')
                folder, img_name = folder_img.split(',')
                key = f"{folder}/{img_name}"
                label_mapping[key] = char
    
    # 创建输出文件夹
    os.makedirs(output_folder, exist_ok=True)
    
    # 准备收集所有子文件夹的信息
    subfolders = [d for d in os.listdir(imgs_folder) 
                  if os.path.isdir(os.path.join(imgs_folder, d))]
    
    # 新的标签列表
    new_labels = []
    
    # 统计信息
    total_images_processed = 0
    total_groups_created = 0
    
    print(f"开始处理，目标：每个子文件夹生成 {total_images} 张拼接图片\n")
    
    # 遍历每个子文件夹
    for subfolder in subfolders:
        subfolder_path = os.path.join(imgs_folder, subfolder)
        
        # 获取该文件夹中所有的jpg图片
        images = [f for f in os.listdir(subfolder_path) 
                 if f.endswith('.jpg') and os.path.isfile(os.path.join(subfolder_path, f))]
        
        if not images:
            print(f"警告：文件夹 {subfolder} 中没有jpg图片")
            continue
        
        print(f"\n处理文件夹: {subfolder}，共有 {len(images)} 张图片")
        
        # 生成所有可能的图片组合
        print(f"  正在生成所有可能的图片组合...")
        all_combinations = generate_all_combinations(images, min_images, max_images)
        print(f"  共生成 {len(all_combinations)} 种可能的组合")
        
        if len(all_combinations) == 0:
            print(f"  无法生成有效的组合，跳过")
            continue
        
        # 如果组合数量少于目标数量，使用所有组合（可重复使用）
        # 如果组合数量多于目标数量，随机选择目标数量的组合
        if len(all_combinations) <= total_images:
            selected_combinations = all_combinations
            # 如果组合数量不足，通过重复选择来达到目标数量
            if len(all_combinations) < total_images:
                repeats_needed = total_images - len(all_combinations)
                # 随机选择一些组合进行重复
                extra_combinations = random.choices(all_combinations, k=repeats_needed)
                selected_combinations = all_combinations + extra_combinations
        else:
            # 随机选择目标数量的组合
            selected_combinations = random.sample(all_combinations, total_images)
        
        # 随机打乱组合顺序
        random.shuffle(selected_combinations)
        
        # 创建输出子文件夹
        output_subfolder = os.path.join(output_folder, subfolder)
        os.makedirs(output_subfolder, exist_ok=True)
        
        groups_created = 0
        
        # 处理每个选中的组合
        for combo_index, combo_images in enumerate(selected_combinations):
            if groups_created >= total_images:
                break
                
            # 加载并处理图片
            pil_images = []
            labels_for_this_group = []
            valid_combo = True
            
            for img_name in combo_images:
                img_path = os.path.join(subfolder_path, img_name)
                try:
                    # 加载图片
                    img = Image.open(img_path).convert('RGB')
                    
                    # 缩放到目标高度
                    resized_img = resize_image_to_height(img, target_height)
                    pil_images.append(resized_img)
                    
                    # 获取对应的标签
                    key = f"{subfolder}/{img_name.replace('.jpg', '')}"
                    label = label_mapping.get(key, '?')
                    labels_for_this_group.append(label)
                    
                except Exception as e:
                    print(f"  无法加载图片 {img_path}: {e}")
                    valid_combo = False
                    break
            
            if not valid_combo or len(pil_images) < min_images:
                continue
            
            # 水平拼接图片
            total_width = sum(img.width for img in pil_images)
            
            # 创建新的空白图片
            new_image = Image.new('RGB', (total_width, target_height), color='white')
            
            # 逐个粘贴图片
            current_x = 0
            for img in pil_images:
                new_image.paste(img, (current_x, 0))
                current_x += img.width
            
            # 生成输出文件名：concat_{子文件夹}_{数字编号}.jpg
            # 数字编号从1开始，确保在每个子文件夹内是连续的
            output_filename = f"concat_{subfolder}_{groups_created + 1}.jpg"
            output_path = os.path.join(output_subfolder, output_filename)
            
            # 保存新图片
            new_image.save(output_path)
            
            # 记录新图片的标签信息 - 使用新生成的图片名（不含扩展名）
            concatenated_label = ''.join(labels_for_this_group)
            # 使用output_filename（不含.jpg）作为图片名
            image_name_without_ext = output_filename.replace('.jpg', '')
            new_labels.append(f"{subfolder},{image_name_without_ext} {concatenated_label}")
            
            groups_created += 1
            
            # 显示进度
            if groups_created % 50 == 0:
                print(f"  已生成 {groups_created}/{total_images} 张图片")
        
        total_groups_created += groups_created
        total_images_processed += groups_created * max(min_images, 2)  # 粗略估计
        print(f"  文件夹 {subfolder} 处理完成，实际生成 {groups_created} 张拼接图片")
        
        if groups_created < total_images:
            print(f"  注意：只能生成 {groups_created} 张不同的拼接图片（目标：{total_images}）")
    
    # 保存新的标签文件
    new_label_file = os.path.join(output_folder, 'labels.txt')
    with open(new_label_file, 'w', encoding='utf-8') as f:
        for label in new_labels:
            f.write(label + '\n')
    
    print(f"\n{'='*50}")
    print(f"处理完成！")
    print(f"总共生成了 {total_groups_created} 个拼接图片")
    print(f"新标签文件已保存到: {new_label_file}")
    print(f"{'='*50}")

def create_concatenated_images_with_limit(imgs_folder='imgs', label_file='labels.txt', 
                                        output_folder='new_imgs', target_height=32,
                                        min_images=2, max_images=5, images_per_folder=500,
                                        max_combinations=None):
    """
    增强版：在每个子文件夹中生成指定数量的拼接图片，支持组合数量限制
    
    Args:
        imgs_folder: 原始图片文件夹路径
        label_file: 标签文件路径
        output_folder: 输出文件夹路径
        target_height: 目标高度（像素）
        min_images: 每组最少图片数量
        max_images: 每组最多图片数量
        images_per_folder: 每个子文件夹要生成的拼接图片总数
        max_combinations: 最大组合数限制（用于控制内存使用）
    """
    
    # 读取标签文件，建立映射关系
    label_mapping = {}
    with open(label_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                folder_img, char = line.split(' ')
                folder, img_name = folder_img.split(',')
                key = f"{folder}/{img_name}"
                label_mapping[key] = char
    
    # 创建输出文件夹
    os.makedirs(output_folder, exist_ok=True)
    
    # 准备收集所有子文件夹的信息
    print(f"输入文件夹: {imgs_folder}")
    subfolders = [d for d in os.listdir(imgs_folder) 
                  if os.path.isdir(os.path.join(imgs_folder, d))]
    print(f"找到子文件夹: {subfolders}")
    
    # 新的标签列表
    new_labels = []
    
    # 统计信息
    total_groups_created = 0
    
    print(f"开始处理，目标：每个子文件夹生成 {images_per_folder} 张拼接图片\n")
    
    # 遍历每个子文件夹
    for subfolder in subfolders:
        subfolder_path = os.path.join(imgs_folder, subfolder)
        
        # 获取该文件夹中所有的jpg图片
        images = [f for f in os.listdir(subfolder_path) 
                 if f.endswith('.jpg') and os.path.isfile(os.path.join(subfolder_path, f))]
        
        if not images:
            print(f"警告：文件夹 {subfolder} 中没有jpg图片")
            continue
        
        print(f"\n处理文件夹: {subfolder}，共有 {len(images)} 张图片")
        
        # 预加载所有图片到内存
        image_cache = {}
        valid_images = []
        
        for img_name in images:
            try:
                img_path = os.path.join(subfolder_path, img_name)
                img = Image.open(img_path).convert('RGB')
                resized_img = resize_image_to_height(img, target_height)
                image_cache[img_name] = resized_img
                valid_images.append(img_name)
            except Exception as e:
                print(f"  无法加载图片 {img_path}: {e}")
        
        if not image_cache:
            print(f"  没有有效图片，跳过")
            continue
        
        print(f"  成功加载 {len(valid_images)} 张有效图片")
        
        # 创建输出子文件夹
        output_subfolder = os.path.join(output_folder, subfolder)
        os.makedirs(output_subfolder, exist_ok=True)
        
        groups_created = 0
        attempts = 0
        max_attempts = images_per_folder * 20  # 增加尝试次数
        
        # 用于记录已生成的组合，避免重复
        generated_combinations = set()
        
        # 计算理论最大组合数
        theoretical_max = 0
        for k in range(min_images, min(max_images, len(valid_images)) + 1):
            theoretical_max += math.comb(len(valid_images), k)
        print(f"  理论最大不同组合数: {theoretical_max}")
        
        target_count = min(images_per_folder, theoretical_max)
        if target_count < images_per_folder:
            print(f"  注意：理论最大组合数({theoretical_max})小于目标数量({images_per_folder})")
            print(f"  将生成所有 {theoretical_max} 种不同组合")
        
        while groups_created < target_count and attempts < max_attempts:
            attempts += 1
            
            # 随机选择图片数量
            num_images = random.randint(min_images, min(max_images, len(valid_images)))
            
            # 随机选择图片
            selected_images = random.sample(valid_images, num_images)
            
            # 创建组合标识（排序后转为字符串）
            combo_id = ','.join(sorted(selected_images))
            
            # 检查是否已生成过这个组合
            if combo_id in generated_combinations:
                continue
            
            # 获取标签
            labels_for_this_group = []
            for img_name in selected_images:
                key = f"{subfolder}/{img_name.replace('.jpg', '')}"
                label = label_mapping.get(key, '?')
                labels_for_this_group.append(label)
            
            # 获取对应的图片
            pil_images = [image_cache[img_name] for img_name in selected_images]
            
            # 水平拼接图片
            total_width = sum(img.width for img in pil_images)
            
            # 创建新的空白图片
            new_image = Image.new('RGB', (total_width, target_height), color='white')
            
            # 逐个粘贴图片
            current_x = 0
            for img in pil_images:
                new_image.paste(img, (current_x, 0))
                current_x += img.width
            
            # 生成输出文件名：concat_{子文件夹}_{数字编号}.jpg
            output_filename = f"concat_{subfolder}_{groups_created + 1}.jpg"
            output_path = os.path.join(output_subfolder, output_filename)
            
            # 保存新图片
            new_image.save(output_path)
            
            # 记录新图片的标签信息 - 使用新生成的图片名（不含扩展名）
            concatenated_label = ''.join(labels_for_this_group)
            # 使用output_filename（不含.jpg）作为图片名
            image_name_without_ext = output_filename.replace('.jpg', '')
            new_labels.append(f"{subfolder},{image_name_without_ext} {concatenated_label}")
            
            # 记录已生成的组合
            generated_combinations.add(combo_id)
            
            groups_created += 1
            
            # 显示进度
            if groups_created % 50 == 0:
                print(f"  已生成 {groups_created}/{target_count} 张图片")
        
        total_groups_created += groups_created
        print(f"  文件夹 {subfolder} 处理完成，实际生成 {groups_created} 张拼接图片")
        
        if groups_created < images_per_folder:
            if groups_created == theoretical_max:
                print(f"  已生成所有可能的 {theoretical_max} 种不同组合")
            else:
                print(f"  注意：只能生成 {groups_created} 张不同的拼接图片（目标：{images_per_folder}）")
    
    # 保存新的标签文件
    new_label_file = os.path.join(output_folder, 'labels.txt')
    with open(new_label_file, 'w', encoding='utf-8') as f:
        for label in new_labels:
            f.write(label + '\n')
    
    print(f"\n{'='*50}")
    print(f"处理完成！")
    print(f"总共生成了 {total_groups_created} 个拼接图片")
    print(f"新标签文件已保存到: {new_label_file}")
    
    # 显示标签文件的前几行作为示例
    print(f"\n标签文件示例（前5行）:")
    with open(new_label_file, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if i < 5:
                print(f"  {line.strip()}")
            else:
                break
    
    print(f"{'='*50}")
    
    return total_groups_created

if __name__ == "__main__":
    # 使用示例：每个子文件夹生成500张拼接图片
    print("=== 每个子文件夹生成500张拼接图片 ===")
    create_concatenated_images_with_limit(
        imgs_folder=r'C:\Users\19774\Desktop\新建文件夹\filtered_dataset\images',
        label_file=r'C:\Users\19774\Desktop\新建文件夹\filtered_dataset\calligraphy.txt',
        output_folder='new_imgs_test',
        target_height=64,
        min_images=2,
        max_images=5,
        images_per_folder=200  # 每个子文件夹生成500张图片
    )