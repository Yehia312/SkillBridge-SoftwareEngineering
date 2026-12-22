from abc import ABC, abstractmethod
import logging

from backend.services.job_matching import rank_jobs
from backend.services.progress_tracker import calculate_progress


class MatchingStrategy(ABC):
    @abstractmethod
    def rank(self, skills, jobs):
        pass


class CoverageStrategy(MatchingStrategy):
    def rank(self, skills, jobs):
        return rank_jobs(skills, jobs=jobs)


class FewestGapsStrategy(MatchingStrategy):
    def rank(self, skills, jobs):
        return sorted(
            rank_jobs(skills, jobs=jobs),
            key=lambda j: (
                len(j["missing_skills"]),
                -j["matching_score"]
            )
        )


class RecommendationContext:
    def __init__(self, strategy):
        self.strategy = strategy

    def set_strategy(self, strategy):
        self.strategy = strategy

    def recommend(self, skills, jobs):
        return self.strategy.rank(skills, jobs)


class TaskObserver(ABC):
    @abstractmethod
    def update(self, event):
        pass


class ProgressObserver(TaskObserver):
    def __init__(self):
        self.summary = {}

    def update(self, event):
        self.summary = calculate_progress(event["tasks"])


class ActivityObserver(TaskObserver):
    def update(self, event):
        logging.getLogger(__name__).info(
            "Task completion processed: %s",
            event["task_id"]
        )


class TaskSubject:
    def __init__(self):
        self.observers = []

    def attach(self, observer):
        if observer not in self.observers:
            self.observers.append(observer)

    def detach(self, observer):
        if observer in self.observers:
            self.observers.remove(observer)

    def notify(self, event):
        for observer in self.observers:
            observer.update(event)

    def complete_task(self, task_id, tasks):
        self.notify({"task_id": task_id, "tasks": tasks})
