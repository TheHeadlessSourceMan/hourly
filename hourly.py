"""
Tool to generate hourly chimes
"""
import typing
import time
import random
from pathlib import Path
import json
import datetime
from tkinter import messagebox
from playSound import playSound


def stripJsonComments(jsonStr:str)->str:
    """
    Strip comments from a JSON string
    """
    import re
    return re.sub(
        r'//.*?$|/\*.*?\*/','',jsonStr,flags=re.MULTILINE|re.DOTALL)

class HourlyItem:
    """
    A single item that can come up in an hourly chime
    """
    def __init__(self,
        parent:"HourlyItemSet",
        soundFile:str='',
        message:str='',
        jsonData:typing.Optional[typing.Dict[str,typing.Any]]=None,
        jsonFile:str=''):
        """ """
        self.parent:"HourlyItemSet"=parent
        self._watchThread:typing.Optional[typing.Any]=None
        self.randomWeight:float=1.0
        self.soundFile:str=soundFile
        self.message:str=message
        if jsonData is not None:
            self.jsonData=jsonData
        if jsonFile:
            self.load(jsonFile)

    @property
    def jsonData(self)->typing.Dict[str,typing.Any]:
        """
        This object as json
        """
        return {
            "soundFile":self.soundFile,
            "message":self.message,
            "randomWeight":self.randomWeight
        } # later
    @jsonData.setter
    def jsonData(self,
        jsonData:typing.Union[str,typing.Dict[str,typing.Any]]):
        if isinstance(jsonData,str):
            jsonData=stripJsonComments(jsonData)
            jsonData=json.loads(jsonData)
            jsonData=typing.cast(typing.Dict[str,typing.Any],jsonData)
        self.soundFile=jsonData.get("soundFile","")
        self.message=jsonData.get("message","")
        self.randomWeight=float(jsonData.get("randomWeight","1.0"))

    def __call__(self):
        """
        Run this item
        """
        if self.soundFile:
            soundFile=self.soundFile
        else:
            soundFile=self.parent.soundFile
        if soundFile:
            playSound(soundFile)
        if self.message:
            print(self.message)
            messagebox.showwarning("Hourly Task",self.message)
    def doit(self):
        """
        Run this item
        """
        self()

    def unwatch(self):
        """
        stop watching the current file
        """
        if self._watchThread is not None:
            self._watchThread.stop() # pylint: disable=no-member
            self._watchThread=None

    def watch(self,filename:typing.Union[str,Path]):
        """
        Watch a file and reaload if it changes
        """
        from paths.fileWatch import watchForFileChange,FileChange
        def _onFileChange(change:FileChange):
            self.load(change.filename,andSetWatch=False)
        self.unwatch()
        self._watchThread=watchForFileChange(filename,_onFileChange)

    def load(self,filename:typing.Union[str,Path],andSetWatch:bool=True):
        """
        Load object from a file
        """
        if not isinstance(filename,Path):
            filename=Path(filename)
        self.jsonData=filename.read_text("utf-8",errors='ignore')
        if andSetWatch:
            self.watch(filename)

    def __repr__(self)->str:
        return f"{self.message}"


class HourlyItemSet:
    """
    A set of hourly items
    """

    def __init__(self,
        parent:"HourlyItemSet"):
        """ """
        self.parent=parent
        self.randomize:bool=False
        self.items:typing.List[HourlyItem]=[]
        self._nextHourlyItemIdx:int=0
        self._soundFile:typing.Optional[str]=None

    @property
    def soundFile(self)->str:
        """
        Sound file for this group
        """
        if self._soundFile is not None:
            return self._soundFile
        return self.parent.soundFile
    @soundFile.setter
    def soundFile(self,soundFile:str):
        self._soundFile=soundFile

    def weightToIdx(self,weight:float)->int:
        """
        Convert a weight to an item index
        """
        total=0
        for i,item in enumerate(self.items):
            total+=item.randomWeight
            if total>=weight:
                if i<0:
                    return 0
                return i
        return 0

    def getNextItem(self,notItem:typing.Optional[HourlyItem]=None)->HourlyItem:
        """
        Get the next item (either consecutive or weighted random)
        """
        item=self.items[self._nextHourlyItemIdx]
        if self.randomize:
            weightIdx=random.random()*self.totalRandomWeight
            self._nextHourlyItemIdx=self.weightToIdx(weightIdx)
        else:
            self._nextHourlyItemIdx=self._nextHourlyItemIdx+1%len(self.items)
        while notItem is not None and self.items[self._nextHourlyItemIdx]==notItem:
            weightIdx=random.random()*self.totalRandomWeight
            self._nextHourlyItemIdx=self.weightToIdx(weightIdx)
            print("reroll")
        return item

    @property
    def totalRandomWeight(self)->float:
        """
        Total weight of all items combined
        """
        total=0.0
        for item in self.items:
            total+=item.randomWeight
        return total


class HourlyChime(HourlyItemSet):
    """
    Tool to generate hourly chimes
    """
    def __init__(self,
        relativeMinutes:int=-5,
        items:typing.Iterable[HourlyItem]=(),
        randomize:bool=False,
        jsonData:typing.Optional[typing.Dict[str,typing.Any]]=None,
        jsonFile:str=''):
        """ """
        HourlyItemSet.__init__(self,self)
        self.relativeMinutes=relativeMinutes
        self.randomize=randomize
        self.items=list(items)
        self.soundFile=''
        if jsonData is not None:
            self.jsonData=jsonData
        if jsonFile:
            self.load(jsonFile)

    @property
    def jsonData(self)->typing.Dict[str,typing.Any]:
        """
        This object as json
        """
        return {} # later
    @jsonData.setter
    def jsonData(self,jsonData:typing.Union[str,typing.Dict[str,typing.Any]]):
        if isinstance(jsonData,str):
            jsonData=stripJsonComments(jsonData)
            jsonData=json.loads(jsonData)
            jsonData=typing.cast(typing.Dict[str,typing.Any],jsonData)
        self.relativeMinutes=int(jsonData.get("minutes",-5))
        self.randomize=jsonData.get("randomize","f")[0] not in ('f','F')
        self.soundFile=jsonData.get('soundFile','')
        self.items=[]
        for itemData in jsonData["items"]:
            self.items.append(HourlyItem(self,jsonData=itemData))

    def load(self,filename:str):
        """
        Load this object from json file
        """
        with open(filename,"r",encoding="utf-8") as f:
            self.jsonData=f.read()

    def loop(self):
        """
        Loop forever doing hourly chimes
        """
        item=None
        while True:
            now=datetime.datetime.now()
            nextTime=datetime.datetime(
                year=now.year,month=now.month,day=now.day,
                hour=now.hour+0,minute=0,second=now.second)
            if self.relativeMinutes>0:
                nextTime=nextTime+datetime.timedelta(
                    minutes=self.relativeMinutes)
            elif self.relativeMinutes<0:
                nextTime=nextTime-datetime.timedelta(
                    minutes=-self.relativeMinutes)
            delta=nextTime-now
            while delta.total_seconds()<=0:
                nextTime=nextTime+datetime.timedelta(hours=1)
                delta=nextTime-now
            sec=delta.total_seconds()
            minutes=sec/60
            print(f"*** now={now} next={nextTime} in {round(minutes)} minutes ***") # noqa: E501
            time.sleep(sec)
            item=self.getNextItem(notItem=item)
            item()


if __name__=="__main__":
    c=HourlyChime(jsonFile="hourly.json")
    c.loop()
