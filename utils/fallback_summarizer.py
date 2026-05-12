from utils.text_processing import top_sentences


def extractive_summary(text, sentence_count=6):
    sentences = top_sentences(text, sentence_count)
    if not sentences:
        return "No transcript content was available to summarize."
    return " ".join(sentences)
