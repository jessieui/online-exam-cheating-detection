from ultralytics import YOLO

model = YOLO("yolo11n.pt")

print("\n========== YOLO CLASSES ==========\n")

for class_id, class_name in model.names.items():

    print(class_id, "->", class_name)

print("\n==================================")