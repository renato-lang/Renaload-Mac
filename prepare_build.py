"""
Baixa o ffmpeg.exe usando imageio-ffmpeg e prepara a pasta de build.
Rodado automaticamente pelo INSTALAR_E_COMPILAR.bat antes do PyInstaller.
"""
import os
import shutil
import sys

def baixar_ffmpeg():
    try:
        import imageio_ffmpeg
        src = imageio_ffmpeg.get_ffmpeg_exe()
        os.makedirs("ffmpeg_bin", exist_ok=True)
        dst = os.path.join("ffmpeg_bin", "ffmpeg.exe")
        shutil.copy2(src, dst)
        print(f"FFmpeg pronto em: {dst}")
        return True
    except Exception as e:
        print(f"AVISO: nao foi possivel baixar FFmpeg automaticamente: {e}")
        # Tenta encontrar ffmpeg no sistema
        ffmpeg_sys = shutil.which("ffmpeg")
        if ffmpeg_sys:
            os.makedirs("ffmpeg_bin", exist_ok=True)
            dst = os.path.join("ffmpeg_bin", "ffmpeg.exe")
            shutil.copy2(ffmpeg_sys, dst)
            print(f"FFmpeg do sistema copiado para: {dst}")
            return True
        print("AVISO: FFmpeg nao encontrado. Videos podem nao ter audio.")
        return False

if __name__ == "__main__":
    print("=== Preparando build ===")
    baixar_ffmpeg()
    print("=== Preparacao concluida ===")
