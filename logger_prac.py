class Logger:
    def __init__(self,log_level,formatter,destination):
        self.log_level=log_level.value
        self.formatter=formatter
        self.sink=destination
    def log(self,str):
        formatted_string=self.formatter.format(str)
        self.sink.write(formatted_string)
    def info(self,msg):
        if self.log_level<=LogLevel.INFO.value:
            self.log(msg)
    def debug(self,msg):
        if self.log_level<=LogLevel.DEBUG.value:
            self.log(msg)
    def warn(self,msg):
        if self.log_level<=LogLevel.WARN.value:
            self.log(msg)
    def error(self,msg):
        if self.log_level<=LogLevel.ERROR.value:
            self.log(msg)


from abc import ABC,abstractmethod
class Formatter(ABC):
    @abstractmethod
    def format(self,str):
        pass
class ConsoleFormatter(Formatter):
    def format(self, str):
        return "its just a string formatter "+str

class Destination(ABC):
    @abstractmethod
    def write(self,str):
        pass
class ConsoleDestination(Destination):
    def write(self, str):
        print("printing on console",str)

from enum import Enum
class LogLevel(Enum):
    DEBUG = 1
    INFO = 2
    WARN = 3
    ERROR = 4

if __name__=="__main__":
    formatter=ConsoleFormatter()
    destination=ConsoleDestination()
    logger=Logger(LogLevel.DEBUG,formatter,destination)
    logger.info("hello")
    logger.debug("debug")

