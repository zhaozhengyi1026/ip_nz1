"""Native image-token expansion with no model/GPU imports; mirrors pinned chat."""
def render(template,question,grids,downsample_ratio,system_message=''):
    if not isinstance(question,str) or not question.strip():raise ValueError('question required')
    if len(grids)!=1:raise ValueError('bounded canary supports exactly one image')
    if '<image>' not in question:question='<image>\n'+question
    if question.count('<image>')!=1:raise ValueError('ambiguous image placeholder count')
    template.system_message=system_message
    template.append_message(template.roles[0],question)
    template.append_message(template.roles[1],None)
    query=template.get_prompt()
    height,width=grids[0]
    if type(height) is not int or type(width) is not int or height<=0 or width<=0:
        raise ValueError('positive native patch grid required')
    number=height*width*downsample_ratio**2
    if number<=0 or number!=int(number):raise ValueError('image context tokens must be integral')
    token_count=int(number)
    query=query.replace('<image>','<img>'+'<IMG_CONTEXT>'*token_count+'</img>',1)
    return dict(query=query,image_context_tokens=token_count,eos_separator=template.sep.strip())
