import os
import h5py
import numpy as np
from PIL import Image

def create_hdf5_dataset(image_root_folder, label_file, output_hdf5_path, img_height=32):
    """
    将图片和标签制作成HDF5文件
    
    Args:
        image_root_folder: 包含多个子文件夹的根目录，每个子文件夹内是图片数据
        label_file: 标签文件，每行格式：子文件夹名,图片文件名 标签文本
        output_hdf5_path: 输出的HDF5文件路径
        img_height: 图片统一高度（默认为32）
    """
    
    # 获取所有子文件夹并建立映射
    subfolders = [d for d in os.listdir(image_root_folder) 
                  if os.path.isdir(os.path.join(image_root_folder, d))]
    subfolders.sort()  # 确保顺序一致
    
    folder_to_wid = {folder: idx for idx, folder in enumerate(subfolders)}
    
    print(f"找到子文件夹: {subfolders}")
    print(f"文件夹到wids映射: {folder_to_wid}")
    
    # 读取标签文件
    samples = []
    with open(label_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:  # 跳过空行
                continue
                
            # 解析行：格式为 "子文件夹名,图片文件名 标签文本"
            try:
                # 找到第一个空格的位置
                first_space = line.find(' ')
                if first_space == -1:
                    print(f"警告: 第{line_num}行格式不正确，没有找到空格分隔符: {line}")
                    continue
                
                # 前半部分是 "子文件夹名,图片文件名"
                path_part = line[:first_space]
                label_text = line[first_space + 1:]
                
                # 解析路径部分
                if ',' not in path_part:
                    print(f"警告: 第{line_num}行路径部分格式不正确，没有找到逗号: {path_part}")
                    continue
                
                folder_name, img_name = path_part.split(',', 1)
                
                # 验证文件夹是否存在映射
                if folder_name not in folder_to_wid:
                    print(f"警告: 第{line_num}行文件夹 '{folder_name}' 不在子文件夹列表中")
                    continue
                
                samples.append((folder_name, img_name, label_text))
                
            except Exception as e:
                print(f"警告: 第{line_num}行解析失败: {line}")
                print(f"错误信息: {e}")
                continue
    
    print(f"成功解析 {len(samples)} 个样本")
    
    # 初始化存储数组的列表
    all_imgs = []  # 扁平化的图像数据
    all_lbs = []   # 扁平化的标签数据
    img_seek_idxs = []  # 图像起始索引
    lb_seek_idxs = []   # 标签起始索引
    img_lens = []       # 图像宽度
    lb_lens = []        # 标签长度
    wids = []           # 单词ID（对应子文件夹索引）
    img_names = []      # 图片名称字段
    
    img_start_idx = 0
    lb_start_idx = 0
    skipped_samples = 0
    
    for idx, (folder_name, img_name, text) in enumerate(samples):
        # 1. 获取wid（子文件夹对应的索引）
        wid = folder_to_wid[folder_name]
        
        # 2. 处理图像
        img_path = os.path.join(image_root_folder, folder_name, img_name) + ".jpg"
        
        # 检查文件是否存在
        if not os.path.exists(img_path):
            print(f"警告: 图片不存在，跳过: {img_path}")
            skipped_samples += 1
            continue
        
        try:
            # 读取图像并调整高度
            img = Image.open(img_path).convert('L')  # 转为灰度图
            width, height = img.size
            
            # 调整到统一高度（保持宽高比）
            new_width = int(width * img_height / height)
            img = img.resize((new_width, img_height), Image.Resampling.LANCZOS)
            
            # 转换为numpy数组
            img_array = np.array(img)  # shape: (img_height, new_width)
            
            # 记录图像信息
            img_seek_idxs.append(img_start_idx)
            img_lens.append(new_width)  # 存储图像宽度
            
            # 将图像数据添加到扁平化数组中
            all_imgs.append(img_array)
            img_start_idx += new_width
            
            # 3. 处理标签
            # 将文本转换为字符编码
            encoded_text = [ord(c) for c in text]  # 使用Unicode编码
            
            # 记录标签信息
            lb_seek_idxs.append(lb_start_idx)
            lb_lens.append(len(encoded_text))
            
            # 将标签数据添加到扁平化数组中
            all_lbs.extend(encoded_text)
            lb_start_idx += len(encoded_text)
            
            # 4. 记录wids
            wids.append(wid)
            
            # 5. 记录图片名称（不包含扩展名）
            img_names.append(img_name)
            
            if idx < 5:  # 打印前5个样本的信息用于调试
                print(f"样本 {idx+1}: folder={folder_name}(wid={wid}), img={img_name}, label={text}")
                
        except Exception as e:
            print(f"警告: 处理图片失败 {img_path}: {e}")
            skipped_samples += 1
            continue
    
    if skipped_samples > 0:
        print(f"警告: 跳过了 {skipped_samples} 个样本")
    
    if len(wids) == 0:
        print("错误: 没有成功处理任何样本")
        return
    
    # 创建HDF5文件 - 保留必要的字段并添加图片名称
    with h5py.File(output_hdf5_path, 'w') as h5f:
        # 图像数据：将所有图像按列拼接
        total_width = sum(img_lens)
        imgs_array = np.zeros((img_height, total_width), dtype=np.uint8)
        
        current_pos = 0
        for i, img_array in enumerate(all_imgs):
            width = img_array.shape[1]
            imgs_array[:, current_pos:current_pos+width] = img_array
            current_pos += width
        
        h5f.create_dataset('imgs', data=imgs_array, compression='gzip')
        
        # 标签数据
        h5f.create_dataset('lbs', data=np.array(all_lbs, dtype=np.int32), compression='gzip')
        
        # 索引和长度信息
        h5f.create_dataset('img_seek_idxs', data=np.array(img_seek_idxs, dtype=np.int32))
        h5f.create_dataset('lb_seek_idxs', data=np.array(lb_seek_idxs, dtype=np.int32))
        h5f.create_dataset('img_lens', data=np.array(img_lens, dtype=np.int32))
        h5f.create_dataset('lb_lens', data=np.array(lb_lens, dtype=np.int32))
        h5f.create_dataset('wids', data=np.array(wids, dtype=np.int32))
        
        # 添加图片名称字段
        # 由于HDF5支持变长字符串，我们需要创建合适的数据集
        dt = h5py.special_dtype(vlen=str)  # 变长字符串类型
        img_names_dataset = h5f.create_dataset('img_names', shape=(len(img_names),), dtype=dt)
        
        # 写入图片名称
        for i, name in enumerate(img_names):
            img_names_dataset[i] = name
    
    print(f"\nHDF5文件已创建: {output_hdf5_path}")
    print(f"总样本数: {len(wids)}")
    print(f"图像总宽度: {total_width} 像素")
    print(f"标签总长度: {len(all_lbs)} 字符")
    print(f"图片名称字段已保存，包含 {len(img_names)} 个文件名")
    print(f"wids分布: {dict(zip(*np.unique(wids, return_counts=True)))}")

# 使用示例
if __name__ == "__main__":
    create_hdf5_dataset(
        image_root_folder=r"C:\Users\19774\Desktop\新建文件夹\new_imgs_test",
        label_file=r"C:\Users\19774\Desktop\新建文件夹\new_imgs_test\labels.txt",
        output_hdf5_path="C:\\Users\\19774\\Desktop\\新建文件夹\\utils\\data_2\\test.hdf5",
        img_height=64
    )