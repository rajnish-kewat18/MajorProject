with open(r'D:\MajorProject\predict.py', 'r') as f:
    content = f.read()
content = content.replace("'image_size': 256", "'image_size': 128")
content = content.replace('"image_size": 256', '"image_size": 128')
with open(r'D:\MajorProject\predict.py', 'w') as f:
    f.write(content)
print('Done! image_size updated to 128')
