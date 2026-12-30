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

        def playSound( # type: ignore
            filename:typing.Union[str,Path]):
            """
            play a sound file
            """
            if not isinstance(filename,Path):
                filename=Path(filename)
            if filename.suffix!='.wav':
                print(f'WARN: cannot play {filename.suffix} files')
                print('  recommended you install playsound module')
                print('  pip install playsound')
            winsound.PlaySound(str(filename),winsound.SND_FILENAME)
    except ImportError:
        def playSound(filename:typing.Union[str,Path]):
            """
            play a sound file
            """
            _=filename
            raise NotImplementedError(f'Not implemented on {os.name}')
