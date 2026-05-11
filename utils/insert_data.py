def insert_line_at_position(input_file, output_file, insert_pos, insert_content):
    """
    在指定位置插入内容，并更新后续行的编号
    
    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径
        insert_pos: 插入位置的行号（从1开始计数）
        insert_content: 要插入的内容（格式如 "10,1925 连"）
    """
    
    # 读取所有行
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 去除每行末尾的换行符
    lines = [line.rstrip('\n') for line in lines]
    
    # 检查插入位置是否有效
    if insert_pos < 1 or insert_pos > len(lines) + 1:
        raise ValueError(f"插入位置 {insert_pos} 无效，有效范围 1-{len(lines) + 1}")
    
    # 解析插入内容
    # 假设格式为 "序号1,序号2 文字"
    parts = insert_content.strip().split()
    if len(parts) != 2:
        raise ValueError(f"插入内容格式错误: {insert_content}")
    
    num_part = parts[0]  # "10,1925"
    text_part = parts[1]  # "连"
    
    # 解析序号
    num1, num2 = map(int, num_part.split(','))
    
    # 创建新行
    new_line = f"{num1},{num2} {text_part}"
    
    # 在指定位置插入新行
    lines.insert(insert_pos - 1, new_line)
    
    # 更新插入位置之后的所有行的第二个序号
    for i in range(insert_pos, len(lines)):
        line = lines[i]
        # 解析行内容
        parts = line.split()
        if len(parts) == 2:
            num_part = parts[0]
            text_part = parts[1]
            
            # 解析序号
            try:
                n1, n2 = map(int, num_part.split(','))
                
                # 如果第二个序号大于等于插入行的第二个序号，则加1
                if n2 >= num2:
                    # 创建更新后的行
                    updated_line = f"{n1},{n2 + 1} {text_part}"
                    lines[i] = updated_line
            except:
                # 如果行格式不正确，保持不变
                pass
    
    # 写入新文件
    with open(output_file, 'w', encoding='utf-8') as f:
        for line in lines:
            f.write(line + '\n')
    
    print(f"成功在位置 {insert_pos} 插入内容")
    print(f"新内容: {new_line}")
    print(f"后续 {len(lines) - insert_pos} 行的编号已更新")

# 使用示例
input_file = r'C:\Users\19774\Desktop\新建文件夹\calligraphy_single_5\calligraphy_train.txt'
output_file = r'C:\Users\19774\Desktop\新建文件夹\calligraphy_single_5\calligraphy_train.txt'
insert_pos = 22006  # 在第2行后面插入
insert_content = "10,2968 濉"

insert_line_at_position(input_file, output_file, insert_pos, insert_content)