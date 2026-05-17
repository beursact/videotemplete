import os
import subprocess

def get_resolution(filepath):
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", filepath
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode == 0:
        parts = result.stdout.strip().split('x')
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    return None, None

def get_crop(filepath):
    # Analyze 2 seconds starting from 1 second in to avoid initial black frames
    cmd = [
        "ffmpeg", "-ss", "1", "-i", filepath, "-t", "2", "-vf", "cropdetect=24:16:0", "-f", "null", "-"
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    # The output of ffmpeg goes to stderr
    lines = result.stderr.split('\n')
    crop_val = None
    for line in reversed(lines):
        if "crop=" in line:
            parts = line.split("crop=")
            if len(parts) > 1:
                # E.g., '720:640:0:320'
                crop_val = parts[1].split()[0]
                break
    return crop_val

def main():
    os.makedirs("cropped", exist_ok=True)
    files = [f for f in os.listdir('.') if f.endswith(('.mp4', '.mp4_'))]
    processed_count = 0
    
    for f in files:
        width, height = get_resolution(f)
        if width and height:
            # Check if it's approximately 9:16
            ratio = width / height
            if abs(ratio - 9/16) < 0.05:
                print(f"Analyzing {f} ({width}x{height})")
                crop_val = get_crop(f)
                if crop_val:
                    cw, ch, cx, cy = map(int, crop_val.split(':'))
                    # Crop if the dimension is significantly smaller
                    if cw < width - 16 or ch < height - 16:
                        out_path = os.path.join("cropped", f)
                        print(f"  Cropping to {crop_val}...")
                        crop_cmd = [
                            "ffmpeg", "-i", f, "-vf", f"crop={crop_val}", 
                            "-c:a", "copy", "-y", out_path
                        ]
                        subprocess.run(crop_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        processed_count += 1
                    else:
                        print("  No significant padding detected.")
                else:
                    print("  Could not detect crop.")
            else:
                pass # Not a 9:16 video

    print(f"\nDone! Cropped {processed_count} videos and saved them to the 'cropped/' folder.")

if __name__ == "__main__":
    main()
