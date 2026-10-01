"""Fixed supplemental templates; no labels or model dependencies."""
HOLISTIC_VERIFICATION = (
    "Is the complete image description below accurately represented in this image? "
    "Check every requested object, number, property, action and relation, and any "
    "explicitly requested written words or style. Do not judge unrequested beauty. "
    "Description: {prompt}\n"
    "Respond with exactly one word, Yes or No. Begin with Yes or No. Do not explain."
)
ATOMIC_ORIGINAL = "Answer the following question about the image. Answer Yes or No. {question}"
ATOMIC_VERIFICATION = (
    "Look at the image and decide the answer to this question: {question}\n"
    "Respond with exactly one word, Yes or No. Begin with Yes or No. Do not explain."
)
