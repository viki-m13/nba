import sys, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/nba/src/nowcast")
import data, depth
Q = pickle.load(open(f"{data.CACHE}/hold_queries.pkl", "rb"))
depth.reconstruct(Q, f"{data.CACHE}/hold_ladders.pkl")
