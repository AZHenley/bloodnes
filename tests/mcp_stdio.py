# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Start actual stdio servers and drive them with the MCP client SDK."""
import asyncio
import base64
from pathlib import Path
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from protocol import probe


async def session(rom, button, expected):
    params=StdioServerParameters(command=sys.executable,args=['tools/mcp_server.py',str(rom)])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        names={t.name for t in (await client.list_tools()).tools}
        assert len(names)==17

        async def call(tool, **args):
            out=await client.call_tool(tool,args)
            assert not out.isError, out.content
            return out.structuredContent

        assert (await call('cpu',steps=1,pc=32768))['stopped']
        await call('run',steps=[dict(frames=3)])
        saved=await call('save',slot=4)
        trace=await call('dmc_trace',steps=1000)
        assert trace['events'][0]['cycles']==saved['cycles'] and trace['steps']==1000
        assert not trace['truncated'] and await call('status')==saved
        assert (await client.call_tool('dmc_trace',dict(steps=5,limit=1025))).isError
        unplugged = [dict(frames=3, p1=button, unplugged=True)]
        probe = (await call('predict',paths=[unplugged]))['outcomes'][0]
        assert await call('run',steps=unplugged)==probe
        mixed = [dict(frames=1,unplugged=True,p2='Start')]
        assert (await client.call_tool('run',dict(steps=mixed))).isError
        assert await call('restore',slot=4)==saved
        paddle = [dict(frames=3, paddle=dict(position=75,fire=True))]
        probe = (await call('predict',paths=[paddle]))['outcomes'][0]
        assert await call('run',steps=paddle) == probe
        assert await call('restore',slot=4)==saved
        assert (await client.call_tool('run',dict(steps=[dict(frames=1,paddle=dict(position=161))]))).isError
        gun = [dict(frames=1, zapper=dict(x=120,y=110,trigger=True))]
        probe = (await call('predict',paths=[gun]))['outcomes'][0]
        assert await call('run',steps=gun) == probe
        assert await call('restore',slot=4)==saved
        four = [dict(frames=3, p1='B', p3='Start', p4='Select+A')]
        probe = (await call('predict',paths=[four]))['outcomes'][0]
        assert await call('run',steps=four)==probe
        assert (await client.call_tool('run',dict(steps=[dict(frames=1,p3='',mat=[])]))).isError
        assert await call('restore',slot=4)==saved
        mat = [dict(frames=3, mat=[2,3]),dict(frames=4, mat=[6,7])]
        probe = (await call('predict',paths=[mat]))['outcomes'][0]
        assert await call('run',steps=mat) == probe
        assert (await client.call_tool('run',dict(steps=[dict(frames=1,mat=[13])]))).isError
        assert await call('restore',slot=4)==saved
        assert (await call('history',frames=4))['capacity']==4
        await call('run',steps=[dict(frames=3,p1=button)])
        assert (await call('history'))['available']==3
        assert await call('rewind',frames=3)==saved
        steps=[dict(frames=5,p1=button,p2='B')]
        opts=dict(watch=[1,2],until=dict(address=1))
        futures=await call('predict',paths=[steps,[dict(frames=1)]],**opts)
        for bad in [dict(steps=[dict(frames=1),dict(frames=0)]),dict(steps=[dict(frames=1,p1='oops')])]:
            assert (await client.call_tool('run',bad)).isError
        assert (await client.call_tool('restore',dict(slot=15))).isError
        assert await call('status')==saved
        for watch in [[],[0]*128]:
            assert (await client.call_tool('sample',dict(steps=[dict(frames=50)],watch=watch))).isError
        assert await call('status')==saved
        sampled=await call('sample',steps=steps,**opts)
        assert sampled['end']==futures['outcomes'][0]
        assert len(sampled['rows'])==sampled['end']['frame']-saved['frame']
        assert sampled['rows'][-1]==[expected,2]
        assert await call('restore',slot=4)==saved
        executed=await call('run',steps=steps,**opts)
        assert executed==futures['outcomes'][0] and executed['watched']==[expected,2]
        assert (await call('read',address=1,size=2))['bytes']==[expected,2]
        diff=await call('ram_diff',slot=4,relation='increased',value=expected)
        assert dict(address=1,before=0,after=expected) in diff['matches']
        assert len((await call('tiles'))['rows'])==4
        assert len((await call('palette'))['colors'])==32
        assert 'sprites' in await call('sprites')
        png=(await client.call_tool('screen',{})).content[0]
        assert png.mimeType=='image/png' and base64.b64decode(png.data).startswith(b'\x89PNG')
        await call('reset')
        assert await call('restore',slot=4)==saved
        assert not (await call('ram_diff',slot=4))['matches']


async def test():
    with tempfile.TemporaryDirectory() as folder:
        rom=Path(folder)/'probe.nes'
        rom.write_bytes(probe())
        await asyncio.gather(session(rom,'Right+A',129),session(rom,'Left+B',66))
        assert list(Path(folder).iterdir())==[rom]
    print('PASS 17 tools across two isolated MCP clients')


if __name__=='__main__':
    asyncio.run(test())
