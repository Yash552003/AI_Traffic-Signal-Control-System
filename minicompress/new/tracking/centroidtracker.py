
from scipy.spatial import distance as dist
from collections import OrderedDict
import numpy as np

class CentroidTracker:
    def __init__(self, maxDisappeared=20, maxDistance=50):
        self.nextObjectID = 0
        self.objects = OrderedDict()
        self.disappeared = OrderedDict()
        self.maxDisappeared = maxDisappeared
        self.maxDistance = maxDistance

    def register(self, centroid):
        self.objects[self.nextObjectID] = centroid
        self.disappeared[self.nextObjectID] = 0
        self.nextObjectID += 1

    def deregister(self, objectID):
        del self.objects[objectID]
        del self.disappeared[objectID]

    def update(self, rects):

        if len(rects) == 0:
            for oid in list(self.disappeared.keys()):
                self.disappeared[oid] += 1
                if self.disappeared[oid] > self.maxDisappeared:
                    self.deregister(oid)
            return self.objects

        inputCentroids = []

        for (x1,y1,x2,y2) in rects:
            cx = int((x1+x2)/2)
            cy = int((y1+y2)/2)
            inputCentroids.append((cx,cy))

        if len(self.objects) == 0:
            for c in inputCentroids:
                self.register(c)
            return self.objects

        objectIDs = list(self.objects.keys())
        objectCentroids = list(self.objects.values())

        D = dist.cdist(np.array(objectCentroids), np.array(inputCentroids))

        rows = D.min(axis=1).argsort()
        cols = D.argmin(axis=1)[rows]

        usedRows, usedCols = set(), set()

        for r,c in zip(rows, cols):
            if r in usedRows or c in usedCols:
                continue
            if D[r,c] > self.maxDistance:
                continue

            oid = objectIDs[r]
            self.objects[oid] = inputCentroids[c]
            self.disappeared[oid] = 0

            usedRows.add(r)
            usedCols.add(c)

        unusedRows = set(range(D.shape[0])) - usedRows
        unusedCols = set(range(D.shape[1])) - usedCols

        if D.shape[0] >= D.shape[1]:
            for r in unusedRows:
                oid = objectIDs[r]
                self.disappeared[oid] += 1
                if self.disappeared[oid] > self.maxDisappeared:
                    self.deregister(oid)
        else:
            for c in unusedCols:
                self.register(inputCentroids[c])

        return self.objects
