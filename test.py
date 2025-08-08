byte_data = b"w\r\n"
hex_value = hex(ord(byte_data))  # 先转为整数，再转为十六进制字符串
print(hex_value)  # 输出: '0x77'

# 去掉 '0x' 前缀
hex_str = hex(ord(byte_data))[2:]  # 输出: '77'
print(hex_str)