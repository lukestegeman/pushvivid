import logging
import os

logger = logging.Logger('push_vivid')


class CustomFormatter(logging.Formatter):
    """
    Class for customizing the logging system
    """
    
    # log colors
    grey = "\x1b[38;20m"
    yellow = "\x1b[33;20m"
    red = "\x1b[31;20m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"
    
    # log formats
    format = "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
    
    FORMATS = {
        logging.DEBUG: grey + format + reset,
        logging.INFO: grey + format + reset,
        logging.WARNING: yellow + format + reset,
        logging.ERROR: red + format + reset,
        logging.CRITICAL: bold_red + format + reset
    }
    
    def format(self, record):
        """
        Overwrites the logging format
        
        Parameters
        ----------
        record : logging record type
            Record object to be formatted
        
        Returns
        -------
        formatter : logger formatter type
            Formatter object that was overwritten
        """
        
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)


def create_terminal_logger():
    """
    Creates a logger to write to terminal
    
    Parameters
    ----------
    None
    
    Returns
    -------
    None
    """
    
    # terminal output
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    ch.setFormatter(CustomFormatter())
    logger.addHandler(ch)


def create_file_logger():
    """
    Creates a logger to write to file
    
    Parameters
    ----------
    None
    
    Returns
    -------
    None
    """
    
    # file output
    fh = logging.FileHandler(os.path.split(os.path.realpath(__file__))[0] + '/push_vivid.log', 'w+')
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"))
    logger.addHandler(fh)


def create_logger(v):
    """
    Check for the verbose mode argument and calls methods to create loggers to
    write to terminal and file
    
    Parameters
    ----------
    v : boolean
        Boolean for toggling verbose mode to write to terminal or not
    
    Returns
    -------
    None
    """
    
    # create a terminal logger if verbose flag is given
    if v:
        create_terminal_logger()
    
    # always create a file logger
    create_file_logger()

