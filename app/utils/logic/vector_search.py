import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.logger import get_logger
from app.utils.text.basic_text_utils import process_answer

log = get_logger(__name__)

# Порог косинусного сходства для быстрого векторного поиска.
# Значение выше — строже: возвращается только почти точное совпадение.
DEFAULT_SIMILARITY_THRESHOLD = 0.9


class VectorSearch:
    """Быстрый поиск ответа по триграммам символов с косинусным сходством."""

    def __init__(self, text: dict, threshold: float = DEFAULT_SIMILARITY_THRESHOLD) -> None:
        self._context = text
        self._threshold = threshold
        self._vectorizer = None
        self._vectorized_questions = None
        self._answers = None
        self._refresh_context()

    def _refresh_context(self) -> None:
        questions = list(self._context.keys())
        self._answers = list(self._context.values())

        # Создаем триграммы с помощью CountVectorizer
        self._vectorizer = CountVectorizer(ngram_range=(3, 3), analyzer="char")
        self._vectorized_questions = self._vectorizer.fit_transform(questions)

    def find_answer(self, question: str):
        """Возвращает ответ для наиболее похожего вопроса либо None/обработанный результат."""
        new_question_vector = self._vectorizer.transform([question])
        similarities = cosine_similarity(new_question_vector, self._vectorized_questions)
        most_similar_index = int(np.argmax(similarities))
        similarity_score = similarities[0][most_similar_index]

        if similarity_score <= self._threshold:
            return None

        try:
            answer = self._answers[most_similar_index]
        except IndexError as e:
            log.error("Индекс ответа вне диапазона: %s", e)
            return None

        return process_answer(answer)
