"""
play a sound file
"""
import typing
import os
from pathlib import Path

try:
    import playsound # type: ignore

    def playSound( # type: ignore
        filename:typing.Union[str,Path]):
        """
        play a sound file
        """
        playsound.playsound( # pylint: disable=not-callable # type: ignore
            str(filename))

except ImportError:
    try:
        import winsound
        import ctypes

        MCI=ctypes.windll.winmm.mciSendStringW
        def playSoundMCI(filename:typing.Union[str,Path]):
            """
            Play a sound file using Windows
            Media Control Interface (MCI)
            """
            if not isinstance(filename,Path):
                filename=Path(filename)
            MCI(f'open "{str(filename)}" type alias myaudio',None,0,None)
            MCI('play myaudio',None,0,None)
            MCI('close myaudio',None,0,None)

        def playSound( # type: ignore
            filename:typing.Union[str,Path]):
            """
            play a sound file
            """
            if not isinstance(filename,Path):
                filename=Path(filename)
            if filename.suffix!='.wav':
                playSoundMCI(filename)
                return
            winsound.PlaySound(str(filename),winsound.SND_FILENAME)
    except ImportError:
        def playSound(filename:typing.Union[str,Path]):
            """
            play a sound file
            """
            _=filename
            raise NotImplementedError(f'Not implemented on {os.name}')
