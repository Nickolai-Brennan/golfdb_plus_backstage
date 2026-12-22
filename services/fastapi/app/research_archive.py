"""Private research archive: content-addressed bytes and durable object receipts.

Only opted-in operators may access this module via the authenticated API.
Discovery metadata is never interpreted as source approval or ingestion consent.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import SpooledTemporaryFile
from typing import BinaryIO
import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
import secrets

MAX_BYTES = 100 * 1024 * 1024
PART_BYTES = 8 * 1024 * 1024
PREFIX = 'research-lab/'
router = APIRouter(prefix='/api/v1', tags=['Private research archive'])


def operator(key: str | None = Header(None, alias='X-Research-Operator-Key')):
    expected = os.getenv('GOLFDB_OPERATOR_KEY')
    if not expected:
        raise HTTPException(503, 'Archive service disabled')
    if not key or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(403, 'Archive operator required')


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def validate_filename(filename):
    if not filename or len(filename) > 255 or filename in ('.', '..') or re.search(r'[\\/\x00-\x1f]', filename):
        raise ValueError('Use a plain original filename')


def error_code(exc):
    return str(exc.response.get('Error', {}).get('Code', ''))


class CloudArchive:
    def __init__(self, client=None, bucket=None, prefix=PREFIX):
        self.bucket = bucket or os.getenv('GOLFDB_S3_BUCKET')
        if not self.bucket:
            raise RuntimeError('Private bucket not configured')
        self.prefix = prefix
        self.client = client or boto3.client(
            's3', endpoint_url=os.getenv('GOLFDB_S3_ENDPOINT_URL') or os.getenv('AWS_ENDPOINT_URL_S3'),
            region_name=os.getenv('AWS_REGION') or os.getenv('AWS_DEFAULT_REGION'),
            config=Config(signature_version='s3v4', s3={'addressing_style': 'path'},
                          request_checksum_calculation='when_required', response_checksum_validation='when_required',
                          retries={'mode': 'standard', 'max_attempts': 4}, connect_timeout=10, read_timeout=90))

    def read_json(self, key):
        try:
            body = self.client.get_object(Bucket=self.bucket, Key=key)['Body']
        except ClientError as exc:
            if error_code(exc) in ('NoSuchKey', '404', 'NotFound'):
                return None
            raise
        try:
            return json.load(body)
        finally:
            body.close()

    def immutable_document(self, kind, record_id, row):
        """Conditional write + exact readback. No overwrite fallback."""
        key = self.prefix + kind + '/' + record_id + '.json'
        existing = self.read_json(key)
        if existing is not None:
            return existing, False
        try:
            self.client.put_object(Bucket=self.bucket, Key=key, Body=canonical(row),
                                   ContentType='application/json', IfNoneMatch='*')
        except ClientError as exc:
            if error_code(exc) not in ('PreconditionFailed', '412', 'ConditionalRequestConflict', '409'):
                raise
            existing = self.read_json(key)
            if existing is None:
                raise RuntimeError('Concurrent write unresolved; inspect before retry') from exc
            return existing, False
        verified = self.read_json(key)
        if verified != row:
            raise RuntimeError('Document readback mismatch')
        return verified, True

    def discover(self, *, filename, source_id, sha256, size_bytes, classification, mime_type):
        validate_filename(filename)
        if not re.fullmatch(r'[0-9a-f]{64}', sha256) or size_bytes < 0:
            raise ValueError('Invalid source fingerprint')
        revision = fingerprint({'provider': 'project_attachment', 'id': source_id, 'sha256': sha256})
        row = {'id': revision, 'filename': filename, 'source_id': source_id, 'source_revision': sha256,
               'sha256': sha256, 'size_bytes': size_bytes, 'mime_type': mime_type, 'classification': classification,
               'provider': 'project_attachment', 'object_ref': None, 'created_at': timestamp(),
               'rights': 'unreviewed', 'status': 'discovered_pending_approval', 'ingestion_enabled': False,
               'archive_sha256': None, 'verification': 'local source bytes hashed; raw bytes not uploaded'}
        return self.immutable_document('discovery', revision, row)

    def verify_object(self, key, digest, size):
        obj = self.client.get_object(Bucket=self.bucket, Key=key)
        body = obj['Body']
        try:
            h = hashlib.sha256(); actual_size = 0
            for chunk in body.iter_chunks(chunk_size=1024*1024):
                h.update(chunk); actual_size += len(chunk)
            if actual_size != size or h.hexdigest() != digest:
                raise RuntimeError('Cloud bytes differ from source checksum or size')
        finally:
            body.close()

    def archive(self, stream: BinaryIO, filename: str):
        validate_filename(filename)
        stream.seek(0); h = hashlib.sha256(); size = 0
        while chunk := stream.read(1024*1024):
            size += len(chunk); h.update(chunk)
            if size > MAX_BYTES: raise ValueError('File exceeds 100 MiB limit')
        if not size: raise ValueError('Empty file')
        digest = h.hexdigest()
        revision = fingerprint({'filename': filename, 'sha256': digest})
        receipt_key = self.prefix + 'receipts/' + revision + '.json'
        key = self.prefix + 'raw/sha256/' + digest
        existing = self.read_json(receipt_key)
        if existing is not None:
            self.verify_object(key, digest, size)
            return existing, False
        stream.seek(0)
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            if error_code(exc) not in ('404','NoSuchKey','NotFound'):
                raise
            # Multipart transfer starts at 8 MiB. Bounded concurrency avoids exhausting the host.
            # Same digest identifies same bytes; an overlapping identical write is harmless.
            self.client.upload_fileobj(stream, self.bucket, key,
                ExtraArgs={'ContentType':'application/octet-stream','Metadata':{'sha256':digest}},
                Config=TransferConfig(multipart_threshold=PART_BYTES,multipart_chunksize=PART_BYTES,
                                      max_concurrency=2,max_io_queue=4,use_threads=True))
        self.verify_object(key, digest, size)
        row = {'id': revision,'filename':filename,'sha256':digest,'size_bytes':size,'provider':'s3',
               'object_ref':f's3://{self.bucket}/{key}','created_at':timestamp(),'rights':'unreviewed',
               'status':'archived_pending_review','verification':'full cloud byte readback SHA-256',
               'archive_sha256':digest,'ingestion_enabled':False}
        return self.immutable_document('receipts', revision, row)

    def list_records(self, kind, limit=100, offset=0):
        # Bounded metadata listing. At scale replace with indexed database paging.
        rows = []; seen = 0
        for page in self.client.get_paginator('list_objects_v2').paginate(Bucket=self.bucket,Prefix=self.prefix+kind+'/'):
            for obj in page.get('Contents', []):
                if not obj['Key'].endswith('.json'): continue
                seen += 1
                if seen <= offset: continue
                item = self.read_json(obj['Key'])
                if item is not None: rows.append(item)
                if len(rows) >= limit: return rows
        return rows


@router.get('/catalog/stack', dependencies=[Depends(operator)])
def stack_registry(limit:int=Query(100,ge=1,le=250)):
    data=json.loads(Path(__file__).with_name('research_stack.json').read_text())
    return {'items':data[:limit],'total':len(data),'limit':limit,'offset':0}


@router.get('/archive/status', dependencies=[Depends(operator)])
def archive_status():
    try:
        storage = CloudArchive()
        storage.client.head_bucket(Bucket=storage.bucket)
        return {'provider':'s3','cloud_configured':True,'live_verified':True,'max_bytes':MAX_BYTES,
                'multipart_threshold_bytes':PART_BYTES,'access':'authenticated archive operator only'}
    except Exception:
        raise HTTPException(502, 'Private bucket verification failed')


@router.get('/archive', dependencies=[Depends(operator)])
def list_archive(limit:int=Query(100,ge=1,le=250), offset:int=Query(0,ge=0,le=10000)):
    try: return CloudArchive().list_records('receipts',limit,offset)
    except Exception: raise HTTPException(502, 'Private archive unavailable')


@router.get('/archive/discovery', dependencies=[Depends(operator)])
def list_discovery(limit:int=Query(100,ge=1,le=250), offset:int=Query(0,ge=0,le=10000)):
    try: return CloudArchive().list_records('discovery',limit,offset)
    except Exception: raise HTTPException(502, 'Private source discovery unavailable')


@router.post('/archive', dependencies=[Depends(operator)], status_code=201)
async def upload(request:Request,response:Response,filename:str=Query(...,min_length=1,max_length=255),approved:bool=Query(False)):
    if not approved: raise HTTPException(400,'Explicit private archival approval required')
    try: validate_filename(filename)
    except ValueError as exc: raise HTTPException(400,str(exc))
    try:
        if request.headers.get('content-length') and int(request.headers['content-length']) > MAX_BYTES:
            raise HTTPException(413,'File exceeds 100 MiB')
    except ValueError: raise HTTPException(400,'Invalid Content-Length')
    with SpooledTemporaryFile(max_size=1024*1024,mode='w+b') as temp:
        size=0
        async for chunk in request.stream():
            size+=len(chunk)
            if size>MAX_BYTES: raise HTTPException(413,'File exceeds 100 MiB')
            await run_in_threadpool(temp.write, chunk)
        try: row,created=await run_in_threadpool(lambda: CloudArchive().archive(temp,filename))
        except ValueError as exc: raise HTTPException(400,str(exc))
        except Exception: raise HTTPException(502,'Archive or verification failed; inspect stored receipt before retry')
    response.status_code=201 if created else 200
    return row
