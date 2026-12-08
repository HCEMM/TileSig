import sys, re

with open(sys.argv[1], 'r', encoding='utf-8') as f:
    c = f.read()

print(f"Size: {len(c)} bytes")
print(f"Dimensions: {c.split('width=\"')[1].split('\"')[0]}x{c.split('height=\"')[1].split('\"')[0]}")
print(f"<image> tags: {c.count('<image')}")
print(f"<text> tags: {c.count('<text')}")
print(f"<rect> tags: {c.count('<rect')}")

# Find first image
imgs = re.findall(r'<image[^>]+>', c)
if imgs:
    img = imgs[0]
    print(f"First image: {img[:300]}...")
    # Check if it has href
    href = re.search(r'href="([^"]+)"', img)
    if href:
        data = href.group(1)
        print(f"Image href length: {len(data)} chars")
        print(f"Starts with: {data[:50]}...")
    else:
        print("No href in image!")
        print("Full image tag:", img[:500])
else:
    print("NO IMAGES FOUND")
    # Check what's after the white background rect
    idx = c.find('fill="white"')
    if idx >= 0:
        print(f"Content after white rect: {c[idx+20:idx+500]}")
