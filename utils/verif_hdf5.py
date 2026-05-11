# import h5py

# def verify_hdf5(hdf5_path):
#     """验证生成的HDF5文件是否正确"""
#     with h5py.File(hdf5_path, 'r') as h5f:
#         print("HDF5文件内容:")
#         for key in h5f.keys():
#             data = h5f[key][:]
#             print(f"  {key}: shape={data.shape}, dtype={data.dtype}")
        
#         # 验证第一个样本
#         img_seek = h5f['img_seek_idxs'][100]
#         img_len = h5f['img_lens'][100]
#         lb_seek = h5f['lb_seek_idxs'][100]
#         lb_len = h5f['lb_lens'][100]
#         wid = h5f['wids'][100]
        
#         print(f"\n第10个样本:")
#         print(f"  图像索引: {img_seek}, 图像宽度: {img_len}")
#         print(f"  标签索引: {lb_seek}, 标签长度: {lb_len}")
#         print(f"  单词ID: {wid}")
        
#         # 解码标签
#         lbs = h5f['lbs'][lb_seek:lb_seek+lb_len]
#         text = ''.join(chr(ch) for ch in lbs)
#         print(f"  标签文本: {text}")

# # 验证
# verify_hdf5("C:\\Users\\19774\\Desktop\\新建文件夹\\test.hdf5")

import h5py

def inspect_hdf5_basic(file_path):
    """
    基本查看HDF5文件结构
    """
    with h5py.File(file_path, 'r') as f:
        print("=== HDF5文件基本信息 ===")
        print(f"文件路径: {file_path}")
        print(f"文件模式: {f.mode}")
        print(f"文件中的根级键: {list(f.keys())}")
        
        # 递归查看所有内容
        def print_attrs(name, obj):
            print(f"\n名称: {name}")
            print(f"类型: {type(obj)}")
            if isinstance(obj, h5py.Dataset):
                print(f"  形状: {obj.shape}")
                print(f"  数据类型: {obj.dtype}")
                print(f"  数据示例: {obj[0] if obj.shape[0] > 0 else '空'}")
                # 查看数据集的属性
                if obj.attrs:
                    print(f"  属性: {dict(obj.attrs)}")
            elif isinstance(obj, h5py.Group):
                print(f"  包含的子项: {list(obj.keys())}")
                if obj.attrs:
                    print(f"  属性: {dict(obj.attrs)}")
        
        f.visititems(print_attrs)

# 使用示例
inspect_hdf5_basic(r'C:\Users\19774\Desktop\新建文件夹\utils\data\train.hdf5')