import os
import sys
import time
import random
import glob
import subprocess
import argparse

# Annex B H.264 Start code prefixes
MARKER1 = b'\x00\x00\x00\x01'
MARKER2 = b'\x00\x00\x01'

def get_tmp_file_name(ext):
    random_id = f"splitter-{random.random()}-{int(time.time() * 1000)}.{ext}"
    return os.path.join(os.getenv('TMPDIR', '/tmp') if os.name != 'nt' else os.getenv('TEMP', 'C:\\Temp'), random_id)

def find_marker(buffer, offset=0):
    if offset == -1:
        return -1

    idx1 = buffer.find(MARKER1, offset)
    idx2 = buffer.find(MARKER2, offset)

    if idx1 == -1 and idx2 == -1:
        if offset < len(buffer):
            return len(buffer)
        else:
            return -1
    
    if idx1 == -1: return idx2
    if idx2 == -1: return idx1
    return min(idx1, idx2)

def info_message(message):
    print(f"[ SPLITTER ] {message}")

def fatal_error(message):
    print(f"[ SPLITTER ] FATAL ERROR {message.strip()}", file=sys.stderr)
    sys.exit(1)

def do_exec(command):
    clean_command = " ".join(command.split())
    result = subprocess.run(clean_command, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        error_msg = result.stdout or result.stderr or f"Command failed with exit code {result.returncode}"
        fatal_error(error_msg)

def split_single_file(input_file_path, audio_stream, video_stream):
    """Parses a single file and appends raw streams directly to given file handles"""
    try:
        with open(input_file_path, 'rb') as f:
            data = f.read()
    except Exception as e:
        fatal_error(f"Failed to read {input_file_path}: {e}")

    start = find_marker(data, 0)
    if start == -1:
        return False

    while True:
        end = find_marker(data, start + 2)
        if end == -1:
            break

        frame = data[start:end]
        
        try:
            idx_of_one = frame.index(b'\x01')
            frame_type = frame[idx_of_one + 1]
        except (ValueError, IndexError):
            frame_type = None

        if frame_type in [249, 252, 253]:
            pass
        elif frame_type == 250:
            try:
                data_start = frame.index(b'\x01')
                audio_frame = frame[data_start + 6:]
                audio_stream.write(audio_frame)
            except ValueError:
                pass
        else:
            video_stream.write(frame)

        start = end
    return True

def process_file_group(input_files, output_file, use_h265=False):
    """Splits multiple files, builds intermediate tracks, and muxes them"""
    audio_tmp = get_tmp_file_name('pcm')
    video_tmp = get_tmp_file_name('h264')
    mp3_tmp = get_tmp_file_name('ogg')

    info_message(f"Splitting and joining {len(input_files)} source file(s)...")
    
    with open(audio_tmp, 'wb') as audio_stream, open(video_tmp, 'wb') as video_stream:
        for file_path in input_files:
            info_message(f"-> Processing: {os.path.basename(file_path)}")
            split_single_file(file_path, audio_stream, video_stream)

    info_message('Converting combined PCM into MP3...')
    do_exec(f"ffmpeg -y -hide_banner -loglevel warning -f alaw -ar 8000 -ac 1 -i {audio_tmp} {mp3_tmp}")
    
    # Determine video codec argument based on flag
    video_codec = "libx264" if use_h264 else "copy"
    if use_h264:
        info_message('Generating final output file (Transcoding to H.265/HEVC)...')
    else:
        info_message('Generating final output file (Stream Copy)...')
        
    do_exec(f"ffmpeg -y -hide_banner -loglevel warning -i {video_tmp} -i {mp3_tmp} -c:a copy -c:v {video_codec} {output_file}")

    # Cleanup intermediate processing files
    for tmp_file in [audio_tmp, video_tmp, mp3_tmp]:
        try:
            os.remove(tmp_file)
        except OSError:
            pass

def main():
    parser = argparse.ArgumentParser(description="Wildcard Splitter, Merger & H.265 Transcoder Utility")
    parser.add_argument('-i', '--input', type=str, required=True, help="Input path (supports wildcards like 'dir/*.dat')")
    parser.add_argument('-o', '--output', type=str, required=True, help="Output path/directory")
    parser.add_argument('--merge', action='store_true', help="Merge all files matching wildcard into a single output file")
    parser.add_argument('--h264', action='store_true', help="Convert final video track into H.264 format instead of raw stream copy")
    
    args = parser.parse_args()

    # Resolve wildcard paths
    input_pattern = os.path.abspath(args.input)
    matched_files = sorted(glob.glob(input_pattern))

    if not matched_files:
        fatal_error(f"No files matched pattern: {args.input}")

    # Case A: Merge all matching files into one target file
    if args.merge:
        output_file = os.path.abspath(args.output)
        if os.path.exists(output_file) and os.path.isdir(output_file):
            fatal_error(f"Output must be a file path, not a directory when using --merge: {output_file}")
        
        process_file_group(matched_files, output_file, use_h265=args.h265)
        info_message('Done processing merge, bye!')

    # Case B: Process multiple files individually 
    else:
        output_dir = os.path.abspath(args.output)
        
        for file in matched_files:
            if not os.path.isfile(file):
                continue
                
            if os.path.isdir(output_dir):
                base_name = os.path.splitext(os.path.basename(file))[0] + "_converted.mp4"
                individual_output = os.path.join(output_dir, base_name)
            else:
                individual_output = output_dir if len(matched_files) == 1 else file + "_converted.mp4"

            info_message(f"Processing standalone file: {file}")
            process_file_group([file], individual_output, use_h264=args.h264)
            
        info_message('Done processing individual files, bye!')

if __name__ == "__main__":
    main()