# -*- coding: utf-8 -*-
"""lljoye BLDC Motor Tasarım v4 – başlatıcı:  python baslat.py"""
import multiprocessing as mp, os, sys
if __name__ == "__main__":
    mp.freeze_support()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ana; ana.calistir()
