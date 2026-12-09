"""Read public manifest/config metadata only; never download image layers or save tokens."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.request

DIGEST='sha256:82e0d379a5dedd6303c89eda57bcc434c40be11f249ddfadfd5673b84351e806'
TAG='2.0.1-cuda11.7-cudnn8-runtime'
ACCEPT='application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.index.v1+json'

def fetch(url,headers=None,limit=524288):
    request=urllib.request.Request(url,headers=headers or {})
    try:r=urllib.request.urlopen(request,timeout=25)
    except urllib.error.HTTPError as error:r=error
    with r:
        body=r.read(limit+1)
        if len(body)>limit:raise ValueError('metadata size limit exceeded')
        return r.status,r.headers,body

def inspect(output):
    output.mkdir(parents=True,exist_ok=False)
    routes=[]
    for host in ['docker.io','registry-1.docker.io']:
        status,headers,body=fetch('https://'+host+'/v2/pytorch/pytorch/manifests/'+TAG,{'Accept':ACCEPT})
        try:json.loads(body);valid=True
        except (ValueError,UnicodeError):valid=False
        routes.append({'host':host,'status':status,'content_type':headers.get('Content-Type'),
                       'has_auth_challenge':bool(headers.get('WWW-Authenticate')),'json_valid':valid,
                       'body_sha256':hashlib.sha256(body).hexdigest(),'body_bytes':len(body)})
        (output/(host+'-unauthenticated-body.txt')).write_bytes(body)
    status,_,body=fetch('https://auth.docker.io/token?service=registry.docker.io&scope=repository:pytorch/pytorch:pull')
    if status!=200:raise ValueError('anonymous registry authorization failed')
    token=json.loads(body)['token']
    authorized={'Accept':ACCEPT,'Authorization':'Bearer '+token}
    manifests={}
    for name,reference in [('tag',TAG),('frozen',DIGEST)]:
        status,headers,body=fetch('https://registry-1.docker.io/v2/pytorch/pytorch/manifests/'+reference,authorized)
        if status!=200:raise ValueError('manifest status '+str(status))
        sha='sha256:'+hashlib.sha256(body).hexdigest()
        if name=='frozen' and sha!=DIGEST:raise ValueError('immutable manifest mismatch')
        doc=json.loads(body)
        (output/(name+'-manifest.json')).write_bytes(body)
        manifests[name]={'content_sha256':sha,'header_digest':headers.get('Docker-Content-Digest'),
                         'media_type':doc.get('mediaType'),'schema_version':doc.get('schemaVersion'),
                         'layer_count':len(doc.get('layers',[])),'config_digest':doc.get('config',{}).get('digest')}
    frozen=json.loads((output/'frozen-manifest.json').read_bytes())
    config_digest=frozen['config']['digest']
    status,_,body=fetch('https://registry-1.docker.io/v2/pytorch/pytorch/blobs/'+config_digest,authorized)
    if status!=200 or 'sha256:'+hashlib.sha256(body).hexdigest()!=config_digest:raise ValueError('config identity mismatch')
    config=json.loads(body);(output/'frozen-config.json').write_bytes(body)
    result={'scope':'public_registry_metadata_no_layers_or_install','routes':routes,'manifests':manifests,
            'frozen_digest_verified':True,'config_architecture':config.get('architecture'),'config_os':config.get('os'),
            'image_environment':config.get('config',{}).get('Env',[]),'credentials_saved':False,'layers_downloaded':0}
    (output/'receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    inspect(p.parse_args().output)
