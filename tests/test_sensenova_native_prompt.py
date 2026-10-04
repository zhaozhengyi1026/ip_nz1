import unittest
from scripts.sensenova_native_prompt import render


class ConversationFixture:
    roles=('user','assistant')
    sep='<|im_end|>\n'
    def __init__(self):self.messages=[]
    def append_message(self,role,text):self.messages.append((role,text))
    def get_prompt(self):return '\n'.join(f'{role}:{text or ""}' for role,text in self.messages)


class NativePromptTests(unittest.TestCase):
    def test_exact_grid_token_count_and_prompt_preserved(self):
        result=render(ConversationFixture(),'Answer only Yes or No.',[[16,16]],.5)
        self.assertEqual(result['image_context_tokens'],64)
        self.assertEqual(result['query'].count('<IMG_CONTEXT>'),64)
        self.assertIn('Answer only Yes or No.',result['query'])
        self.assertEqual(result['eos_separator'],'<|im_end|>')

    def test_existing_marker_not_duplicated(self):
        result=render(ConversationFixture(),'<image>\nIs a cat present?',[[32,32]],.5)
        self.assertEqual(result['query'].count('<img>'),1)
        self.assertNotIn('<image>',result['query'])

    def test_multiple_images_or_nonintegral_grid_rejected(self):
        for question,grids in (('<image> <image>',[[16,16]]),('question',[[16,16],[16,16]]),
                               ('question',[[1,1]]),('question',[[0,16]])):
            with self.assertRaises(ValueError):render(ConversationFixture(),question,grids,.5)


if __name__=='__main__':unittest.main()
