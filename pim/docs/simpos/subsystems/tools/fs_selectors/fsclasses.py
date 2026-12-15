"""Which class names are in the file-system family (OURS selection, from
the brief's list plus names found in the sweep)."""
import re

EXPLICIT = {
    'directory', 'permanent_directory', 'pathname', 'file', 'volume', 'fdd_volume', 'fdd', 'floppy',
    'mt', 'magnetic_tape', 'device', 'disk', 'file_backup', 'stream', 'index', 'world',
    'logical_name', 'file_utility', 'file_manipulator', 'file_type', 'file_accessor',
    'logical_file', 'physical_binary_file',
}
PAT = re.compile(r'(^|_)files?($|_)|directory|pathname|volume|(^|_)fdd|floppy|magnetic_tape|'
                 r'(^|_)mt($|_)|(^|_)disk($|_)|backup|logical_name|(^|_)device($|_)|'
                 r'binary_file|text_file|table_file')
# window-family or unrelated names the pattern would catch
EXCLUDE_PAT = re.compile(r'window|(^|_)win($|_)|menu|bitmap|display|mouse|keyboard|font|sash|pane|printer_device$')


def strip(c):
    return c.split('##', 1)[-1]


def is_fs_class(c):
    n = strip(c)
    if n in EXPLICIT:
        return True
    return bool(PAT.search(n)) and not EXCLUDE_PAT.search(n)
