#!/usr/bin/env python3
"""[CHOSEN, not recovered] Lexical D3D9 seam inventory; no SDK or compiler needed.

Run from any directory. All paths and ordering are repository relative. This scans
source, including inactive platform/editor arms, rather than claiming runtime reach.
Unknown receivers remain visible; it is deliberately not a C++ type checker.
"""

import argparse
import bisect
import collections
import csv
import hashlib
import json
from pathlib import Path
import random
import re
import time

ROOT = Path(__file__).resolve().parents[2]
ROOTS = ('Code/BF2/RendDX9/', 'Code/BF2/Geom/', 'Code/BF2/GeomMisc/',
         'Code/BF2/RendMisc/', 'Code/RendDX9Abi/')
EXTENSIONS = {'.cpp', '.cxx', '.cc', '.c', '.h', '.hpp', '.inl', '.inc'}
# Source-local SDK prefixes whose contracts are declared in the scanned sources.
ALIASES = {'SplineD3dxMesh': 'ID3DXMesh', 'RendD3dxMesh': 'ID3DXMesh',
           'LightmapD3dxMesh': 'ID3DXMesh', 'LodD3DXMesh': 'ID3DXMesh',
           'LodD3DXBuffer': 'ID3DXBuffer', 'ProbeD3DXBuffer': 'ID3DXBuffer',
           'RenderToSurface': 'ID3DXRenderToSurface', 'IHemiD3DXEffect': 'ID3DXEffect'}
TYPE = r'(?:IDirect3D\w*9(?:Ex)?|ID3DX\w+|IUnknown|LPDIRECT3D\w+|LPD3DX\w+|' + '|'.join(ALIASES) + ')'
TYPE_RE = re.compile(r'\b' + TYPE + r'\b')
MENTION = re.compile(r'\b(?:IDirect3D\w*|ID3DX\w*|LPDIRECT3D\w*|LPD3DX\w*|D3D[A-Z_0-9]\w*|Direct3DCreate9)\b')
# Full D3D9 interface vocabulary, including inherited resource/IUnknown methods.
# This only selects candidates; a method name never establishes a receiver type.
METHODS = set('''QueryInterface AddRef Release RegisterSoftwareDevice GetAdapterCount
GetAdapterIdentifier GetAdapterModeCount EnumAdapterModes GetAdapterDisplayMode
CheckDeviceType CheckDeviceFormat CheckDeviceMultiSampleType CheckDepthStencilMatch
CheckDeviceFormatConversion GetDeviceCaps GetAdapterMonitor CreateDevice
TestCooperativeLevel GetAvailableTextureMem EvictManagedResources GetDirect3D
GetDisplayMode GetCreationParameters SetCursorProperties SetCursorPosition ShowCursor
CreateAdditionalSwapChain GetSwapChain GetNumberOfSwapChains Reset Present GetBackBuffer
GetRasterStatus SetDialogBoxMode SetGammaRamp GetGammaRamp CreateTexture
CreateVolumeTexture CreateCubeTexture CreateVertexBuffer CreateIndexBuffer CreateRenderTarget
CreateDepthStencilSurface UpdateSurface UpdateTexture GetRenderTargetData GetFrontBufferData
StretchRect ColorFill CreateOffscreenPlainSurface SetRenderTarget GetRenderTarget
SetDepthStencilSurface GetDepthStencilSurface BeginScene EndScene Clear SetTransform
GetTransform MultiplyTransform SetViewport GetViewport SetMaterial GetMaterial SetLight
GetLight LightEnable GetLightEnable SetClipPlane GetClipPlane SetRenderState GetRenderState
CreateStateBlock BeginStateBlock EndStateBlock SetClipStatus GetClipStatus GetTexture
SetTexture GetTextureStageState SetTextureStageState GetSamplerState SetSamplerState
ValidateDevice SetPaletteEntries GetPaletteEntries SetCurrentTexturePalette
GetCurrentTexturePalette SetScissorRect GetScissorRect SetSoftwareVertexProcessing
GetSoftwareVertexProcessing SetNPatchMode GetNPatchMode DrawPrimitive DrawIndexedPrimitive
DrawPrimitiveUP DrawIndexedPrimitiveUP ProcessVertices CreateVertexDeclaration
SetVertexDeclaration GetVertexDeclaration SetFVF GetFVF CreateVertexShader SetVertexShader
GetVertexShader SetVertexShaderConstantF GetVertexShaderConstantF SetVertexShaderConstantI
GetVertexShaderConstantI SetVertexShaderConstantB GetVertexShaderConstantB SetStreamSource
GetStreamSource SetStreamSourceFreq GetStreamSourceFreq SetIndices GetIndices
CreatePixelShader SetPixelShader GetPixelShader SetPixelShaderConstantF GetPixelShaderConstantF
SetPixelShaderConstantI GetPixelShaderConstantI SetPixelShaderConstantB GetPixelShaderConstantB
DrawRectPatch DrawTriPatch DeletePatch CreateQuery GetDevice SetPrivateData GetPrivateData
FreePrivateData SetPriority GetPriority PreLoad GetType SetLOD GetLOD GetLevelCount
SetAutoGenFilterType GetAutoGenFilterType GenerateMipSubLevels GetLevelDesc GetSurfaceLevel
LockRect UnlockRect AddDirtyRect GetCubeMapSurface GetVolumeLevel LockBox UnlockBox
AddDirtyBox GetContainer GetDesc Lock Unlock GetDeclaration GetFunction GetDataSize
Issue GetData Capture Apply GetPresentParameters GetBufferPointer GetBufferSize
GetNumFaces GetNumVertices GetFVF GetDeclaration GetNumBytesPerVertex GetOptions
CloneMeshFVF CloneMesh GetVertexBuffer GetIndexBuffer LockVertexBuffer UnlockVertexBuffer
LockIndexBuffer UnlockIndexBuffer GetAttributeTable ConvertPointRepsToAdjacency
ConvertAdjacencyToPointReps GenerateAdjacency UpdateSemantics DrawSubset Optimize
OptimizeInplace SetAttributeTable GetDevice GetDesc GetDC ReleaseDC OnLostDevice
OnResetDevice Begin End Flush Draw DrawTextA DrawTextW PreloadCharacters PreloadGlyphs
PreloadTextA PreloadTextW GetSprite GetTransform SetTransform SetWorldViewRH SetWorldViewLH
GetParameter GetParameterByName GetParameterBySemantic GetParameterElement GetTechnique
GetTechniqueByName GetTechniqueDesc GetParameterDesc GetAnnotationByName GetBool GetInt
GetIntArray GetFloat SetValue GetValue SetBool SetBoolArray SetInt SetIntArray SetFloat
SetFloatArray SetVector SetVectorArray SetMatrix SetMatrixArray SetMatrixPointerArray
SetTexture SetArrayRange SetTechnique ValidateTechnique FindNextValidTechnique IsParameterUsed
BeginPass EndPass CommitChanges SetStateManager GetStateManager CloneEffect GetPool
GetPass GetPassByName GetPassDesc GetFunctionDesc GetString SetString GetVector GetMatrix
GetVectorArray GetFloatArray GetMatrixArray GetTexture GetAnnotation GetAnnotationByName
GetParameterByName GetParameterBySemantic SetMatrixTranspose SetMatrixTransposeArray
SetMatrixTransposePointerArray GetMatrixTranspose GetMatrixTransposeArray
BeginParameterBlock EndParameterBlock ApplyParameterBlock DeleteParameterBlock'''.split())
CONSTANT = re.compile(r'\b(?:D3D[A-Z0-9]+_\w+|D3DX(?:SHADER|FX|MESH|FILTER|IFF)_\w+)\b')
LEX = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|R"(?P<delim>[^\s()\\]{0,16})\([\s\S]*?\)(?P=delim)"|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
TOKEN = re.compile(r'[A-Za-z_]\w*|0[xX][\da-fA-F]+[uUlL]*|\d+(?:\.\d*)?[uUfFlL]*|->|::|[^\s]')


def mask(text, strings=False):
    def replace(m):
        if not strings and not m.group().startswith(('//', '/*')):
            return m.group()
        return re.sub(r'[^\n]', ' ', m.group())
    return LEX.sub(replace, text)


def canonical(name):
    if name in ALIASES:
        return ALIASES[name]
    if name.startswith('LPDIRECT3D'):
        stem = name[len('LPDIRECT3D'):]
        stems = ('Device', 'BaseTexture', 'Texture', 'CubeTexture', 'VolumeTexture',
                 'Volume', 'Surface', 'VertexBuffer', 'IndexBuffer', 'VertexDeclaration',
                 'VertexShader', 'PixelShader', 'Query', 'StateBlock', 'SwapChain', 'Resource')
        return 'IDirect3D' + next((s + '9' for s in stems if s.upper() + '9' == stem), stem)
    if name.startswith('LPD3DX'):
        return 'ID3DX' + name[6:].title()
    return name


def compact(text):
    return ' '.join(text.split())


class Source:
    def __init__(self, path, text=None):
        self.path = path.relative_to(ROOT).as_posix()
        self.text = text if text is not None else path.read_text(encoding='utf-8-sig', errors='replace')
        self.source_lines = self.text.splitlines()
        self.code = mask(self.text)
        self.clean = mask(self.text, strings=True)
        self.lines = [m.start() for m in re.finditer('\n', self.text)]
        self.tokens = list(TOKEN.finditer(self.clean))
        self.starts = [m.start() for m in self.tokens]
        self.t = [m.group() for m in self.tokens]
        self.pairs = {}
        stack = []
        for i, t in enumerate(self.t):
            if t in ('(', '[', '{'):
                stack.append(i)
            elif t in (')', ']', '}') and stack:
                if self.t[stack[-1]] == {')': '(', ']': '[', '}': '{'}[t]:
                    a = stack.pop()
                    self.pairs[a] = i
                    self.pairs[i] = a
        self.bindings = collections.defaultdict(list)
        self.returns = collections.defaultdict(set)
        # Save declaration positions and enclosing brace intervals. Parameters
        # immediately preceding a body belong to that body's interval.
        scopes = []
        self.scopes = []
        for i, t in enumerate(self.t):
            if t == '{':
                scopes.append(i)
            self.scopes.append(tuple(scopes))
            if t == '}' and scopes:
                scopes.pop()
        self.class_scopes = {}
        for m in re.finditer(r'\b(?:struct|class)\s+(\w+)(?:\s*:\s*[^;{]+)?\s*\{', self.clean):
            self.class_scopes[bisect.bisect_left(self.starts, m.end()-1)] = m[1]
        decl = re.compile(r'\b(' + TYPE + r')\b\s*((?:\*\s*|&\s*|const\s+)*)([A-Za-z_]\w*)')
        self.declarations = []
        for m in decl.finditer(self.clean):
            name, typ = m[3], canonical(m[1])
            if name in {'const', 'volatile'}:
                continue
            pos = bisect.bisect_left(self.starts, m.start())
            tail = self.clean[m.end():].lstrip()
            if tail.startswith('('):
                self.returns[name].add(typ)
            else:
                self.bindings[name].append((m.start(), typ, self.scopes[pos]))
            self.declarations.append((m.start(), typ, name, tail.startswith('(')))

    def line(self, pos):
        return bisect.bisect_left(self.lines, pos) + 1

    def span(self, a, b):
        return self.code[self.tokens[a].start():self.tokens[b].end()]

    def arguments(self, opening, closing):
        return self.code[self.tokens[opening].end():self.tokens[closing].start()]

    def receiver_start(self, end):
        """Walk a postfix receiver backwards, balancing calls, indexing and casts."""
        t = self.t
        start = end
        if t[end] in (')', ']') and end in self.pairs:
            start = self.pairs[end]
            if t[end] == ']' or (start and (re.match(r'^[A-Za-z_]\w*$', t[start-1]) or t[start-1] == '>')):
                start = self.receiver_start(start - 1)
        elif t[end] == '>':
            depth = 1
            start = end - 1
            while start >= 0:
                if t[start] == '>':
                    depth += 1
                elif t[start] == '<':
                    depth -= 1
                    if depth == 0:
                        start = max(0, start - 1)
                        break
                start -= 1
        while start >= 2 and t[start-1] in ('->', '.', '::'):
            start = self.receiver_start(start - 2)
        return max(0, start)

    def resolve(self, a, b, symbols, returns):
        ts = self.t[a:b+1]
        expr = self.span(a, b)
        explicit = {canonical(x.group()) for x in TYPE_RE.finditer(expr)}
        if len(explicit) == 1:
            return explicit.pop()
        # A receiver ending in a function call uses its declared return type,
        # never the type of one of the function's arguments.
        if self.t[b] == ')' and b in self.pairs:
            p = self.pairs[b]
            if p > a and self.t[p-1] != '>':
                types = self.returns.get(self.t[p-1], set()) or returns.get(self.t[p-1], set())
                return next(iter(types)) if len(types) == 1 else None
        # In arr[i], the receiver's declaration is arr, not the index i.
        base_tokens = ts
        if self.t[b] == ']' and b in self.pairs:
            base_tokens = self.t[a:self.pairs[b]]
        names = [x for x in base_tokens if re.match(r'^[A-Za-z_]\w*$', x)]
        if not names:
            return None
        name = names[-1]
        pos = self.tokens[b].start()
        scope = self.scopes[b]
        local = [(p, ty) for p, ty, sc in self.bindings.get(name, [])
                 if p < pos and scope[:len(sc)] == sc]
        if local and not any(x in ts for x in ('->', '.')):
            return max(local)[1]
        types = {ty for _, ty, _ in self.bindings.get(name, [])}
        if not types:
            types = symbols.get(name, set())
        return next(iter(types)) if len(types) == 1 else None


def row(src, i, interface, method, args, resolved, kind, receiver=''):
    return dict(file=src.path, line=src.line(src.tokens[i].start()), interface=interface,
                method=method, args_summary=compact(args), resolved='yes' if resolved else 'no',
                scope='renderer-tree' if src.path.startswith(ROOTS) else 'outside',
                kind=kind, receiver=compact(receiver))


def scan(src, symbols, returns):
    rows = []
    t, pairs = src.t, src.pairs
    for i, tok in enumerate(t):
        if i+1 >= len(t) or t[i+1] != '(' or i+1 not in pairs:
            continue
        close = pairs[i+1]
        args = src.arguments(i+1, close)
        if i and t[i-1] in ('->', '.'):
            a = src.receiver_start(i-2)
            typ = src.resolve(a, i-2, symbols, returns)
            if tok in METHODS or (typ and tok[:1].isupper()) or (typ == 'ID3DXEffect' and tok == 'onLostDevice'):
                method = 'OnLostDevice' if tok == 'onLostDevice' else tok
                rows.append(row(src, i, typ or 'unresolved', method, args, bool(typ),
                                'member', src.span(a, i-2)))
        elif re.match(r'^D3DX[A-Z][A-Za-z0-9_]*$', tok) or tok == 'Direct3DCreate9':
            # Upper-case value types are constructors, not D3DX helper functions.
            if tok.isupper():
                continue
            prev = t[i-1] if i else ''
            prev2 = t[i-2] if i > 1 else ''
            if prev in {'__stdcall', 'WINAPI', 'HRESULT', 'void', 'float', 'BOOL', 'UINT', '*', '&'}:
                continue
            if prev == '::' and prev2 in {'dx9rend', 'dice'}:
                continue
            rows.append(row(src, i, 'D3DX free' if tok.startswith('D3DX') else 'D3D9 free',
                            tok, args, True, 'free'))
    # D3DX effect adapters use opaque void* receivers; the helper's contract is
    # explicit in Code/RendDX9Abi/D3dxEffect.h. Preserve the slot in the CSV.
    pat = re.compile(r'\bd3dxSlot\s*<([^;{}]*?)>\s*\(')
    offsets = {0x04: 'AddRef', 0x08: 'Release', 0x10: 'GetParameterDesc',
               0x14: 'GetTechniqueDesc', 0x20: 'GetParameter', 0x24: 'GetParameterByName',
               0xF4: 'FindNextValidTechnique', 0xF8: 'IsParameterUsed'}
    for m in pat.finditer(src.clean):
        i = bisect.bisect_left(src.starts, m.end()-1)
        end = pairs.get(i)
        if end is None or end+1 >= len(t) or t[end+1] != '(' or end+1 not in pairs:
            continue
        finish = pairs[end+1]
        callargs = src.arguments(end+1, finish)
        dispatch = compact(src.arguments(i, end))
        fn = re.sub(r'^(?:::)?(?:renddx9abi::)?\s*', '', m[1].strip())
        interface = 'ID3DXEffect'
        method = re.sub(r'Fn$', '', re.sub(r'^(D3dx|RaFx|Fx|RaBuf|Buf)', '', fn))
        resolved = fn.endswith('Fn') and method != 'Fn'
        if fn.startswith(('RaBuf', 'Buf')):
            interface = 'IUnknown' if method == 'Release' else 'ID3DXBuffer'
            method = {'GetPointer': 'GetBufferPointer', 'GetSize': 'GetBufferSize'}.get(method, method)
        elif fn == 'RaFxCompileEffectFn':
            interface = 'ID3DXEffectCompiler'
        elif fn.startswith('Fx') and src.path.endswith('/RaShaderPermutator.cpp'):
            # MetaFx::generate passes D3DXCreateEffectCompiler's result into
            # readStringArrays/readDeprecationList and these local Fx helpers.
            # Its error object is the separate ID3DXBuffer out parameter.
            interface = 'ID3DXBuffer' if fn == 'FxReleaseFn' and callargs.strip() == 'errors' else 'ID3DXEffectCompiler'
        elif fn.startswith(('unsigned int ', 'void* ')):
            interface = 'ID3DXBuffer'
            method = 'GetBufferSize' if 'unsigned int' in fn else 'GetBufferPointer'
            resolved = True
        elif not fn.startswith(('D3dx', 'RaFx', 'Fx')):
            val = re.search(r',\s*(0x[0-9a-fA-F]+|\d+)\s*$', dispatch)
            method = offsets.get(int(val[1], 0), 'slot:' + (val[1] if val else 'dynamic')) if val else 'slot:dynamic'
            resolved = not method.startswith('slot:')
        rows.append(row(src, i, interface, method,
                        callargs + ' [dispatch: ' + dispatch + ']', resolved, 'effect-slot'))
    # Raw immediate effect COM calls outside d3dxSlot. The explicit D3dx Fn
    # name or known 0x104 slot plus fx/d3dx receiver identifies these source seams.
    pat = re.compile(r'reinterpret_cast\s*<\s*(?:::)?(?:renddx9abi::)?\s*(\w+)\s*>\s*\(')
    for m in pat.finditer(src.clean):
        i = bisect.bisect_left(src.starts, m.end()-1)
        end = pairs.get(i)
        if end is None or end+1 >= len(t) or t[end+1] != '(' or end+1 not in pairs:
            continue
        dispatch = compact(src.arguments(i, end))
        finish = pairs[end+1]
        args = src.arguments(end+1, finish)
        interface = 'ID3DXEffect'
        if m[1].startswith('D3dx') and m[1].endswith('Fn'):
            method = m[1][4:-2]
        elif m[1].startswith('EffectSet') and m[1].endswith('Fn'):
            method = m[1][6:-2]
        elif m[1] in {'IncludeOpenFn', 'IncludeCloseFn'}:
            interface = 'ID3DXInclude'
            method = m[1][7:-2]
        elif '0x104' in dispatch and re.match(r'\s*(?:fx|d3dx)\b', args):
            method = 'CommitChanges'
        else:
            continue
        rows.append(row(src, i, interface, method, args + ' [dispatch: ' + dispatch + ']',
                        True, 'effect-raw'))
    # D3DXCreateEffectCompiler is loaded dynamically in two source TUs.
    for m in re.finditer(r'\b(?:Ra)?D3dx(Create\w+)Fn\s+(\w+)\s*=', src.clean):
        for call in re.finditer(r'\b' + re.escape(m[2]) + r'\s*\(', src.clean):
            i = bisect.bisect_left(src.starts, call.end()-1)
            if i in pairs:
                rows.append(row(src, i, 'D3DX free', 'D3DX' + m[1], src.arguments(i, pairs[i]),
                                True, 'dynamic-free', m[2]))
    return rows


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: r.get(k, '') for k in fields} for r in rows)


def table(headers, rows):
    def cell(v):
        return str(v).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(headers) + ' |',
                      '| ' + ' | '.join('---' for _ in headers) + ' |'] +
                     ['| ' + ' | '.join(cell(v) for v in r) + ' |' for r in rows])


def counts(rows, key):
    return sorted(collections.Counter(key(r) for r in rows).items(), key=lambda x: (-x[1], x[0]))


def group(r):
    name = r['method']
    it = r['interface']
    if 'Effect' in it or 'Effect' in name:
        return 'effect'
    if re.search(r'Font|Sprite', it + name):
        return 'font/sprite'
    if re.search(r'Mesh|Adjacency|VertexBuffer|IndexBuffer|NumFaces|NumVertices|Optimize', it + name) and it.startswith('ID3DX') or re.match(r'D3DX(?:CreateBox|CreateSphere|CreateCylinder|Intersect|Compute|Clean|Valid|Weld|Simplify|Tessellate)', name):
        return 'mesh'
    if re.match(r'D3DX(?:Matrix|Vec|Quaternion|Plane|Color|SH|Float|Fresnel)', name):
        return 'math'
    if re.search(r'Texture|Surface|Volume|ImageInfo', name):
        return 'texture loading'
    return 'other'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=ROOT / 'out/inventory')
    ap.add_argument('--report', type=Path, default=ROOT / 'docs/macos-d3d9-inventory.md')
    opts = ap.parse_args()
    start = time.monotonic()
    sources = []
    for path in sorted((ROOT / 'Code').rglob('*')):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        rel = path.relative_to(ROOT).as_posix()
        # Do not count generated build copies as original source.
        if any(part in {'out', 'CMakeFiles', '__pycache__'} or part.startswith(('obj_', 'bin_')) for part in path.parts):
            continue
        text = path.read_text(encoding='utf-8-sig', errors='replace')
        if rel.startswith(ROOTS) or (MENTION.search(text) and MENTION.search(mask(text, strings=True))):
            sources.append(Source(path))
    symbols, returns = collections.defaultdict(set), collections.defaultdict(set)
    for src in sources:
        for name, values in src.bindings.items():
            symbols[name].update(ty for _, ty, _ in values)
        for name, values in src.returns.items():
            returns[name].update(values)
    rows = sorted([r for src in sources for r in scan(src, symbols, returns)],
                  key=lambda r: (r['file'], r['line'], r['method'], r['args_summary']))
    opts.out.mkdir(parents=True, exist_ok=True)
    fields = ['file', 'line', 'interface', 'method', 'args_summary', 'resolved', 'scope', 'kind', 'receiver']
    d3dx = [r for r in rows if r['interface'].startswith(('ID3DX', 'D3DX')) or r['method'].startswith('D3DX') or r['kind'].startswith('effect-')]
    d3d = [r for r in rows if r not in d3dx]
    write_csv(opts.out / 'd3d9_calls.csv', d3d, fields)
    write_csv(opts.out / 'd3dx_calls.csv', d3dx, fields)
    # Retain literal state IDs/flags on the engine's existing forwarding API as
    # supplementary evidence; these are not added to the COM call totals.
    wrappers = []
    wrapper_name = re.compile(r'^(?:stateManager(?:Set|Clear|Draw)\w*|rendererDraw\w*|(?:vertex|index)Buffer(?:Lock|Unlock)|texture(?:Lock|Unlock)\w*)$')
    for src in sources:
        for i, tok in enumerate(src.t[:-1]):
            if not wrapper_name.match(tok) or src.t[i+1] != '(' or i+1 not in src.pairs:
                continue
            # Exclude declarations/definitions: a type immediately before the
            # unqualified name, or a primitive-typed parameter list, is not a call.
            prev = src.t[i-1] if i else ''
            end = src.pairs[i+1]
            args = src.arguments(i+1, end)
            if prev in {'void', 'bool', 'int', '*'} or re.match(r'\s*(?:unsigned|int|void|const)\b', args):
                continue
            wrappers.append(row(src, i, 'engine forwarding helper', tok, args, True, 'wrapper'))
    write_csv(opts.out / 'd3d9_wrapper_calls.csv', wrappers, fields)
    enums = []
    crossings = []
    for src in sources:
        scope = 'renderer-tree' if src.path.startswith(ROOTS) else 'outside'
        for m in CONSTANT.finditer(src.clean):
            line = src.line(m.start())
            enums.append(dict(file=src.path, line=line, token=m.group(), scope=scope,
                              source=compact(src.source_lines[line-1])))
        for pos, typ, name, is_function in src.declarations:
            line = src.line(pos)
            crossings.append(dict(file=src.path, line=line, interface=typ, name=name,
                                  kind='return/interface' if is_function else 'typed storage/parameter',
                                  scope=scope, source=compact(src.source_lines[line-1])))
        # Opaque fields, containers and byte-offset storage are also crossings;
        # retain annotation evidence rather than silently treating void* as typed.
        for num, line in enumerate(src.source_lines, 1):
            if re.search(r'\b(?:void\s*\*|vc71::\w+|unsigned\s+int)', line) and re.search(r'\b(?:IDirect3D\w+|ID3DX\w+)\b', line) and '//' in line and not line.lstrip().startswith('//'):
                crossings.append(dict(file=src.path, line=num, interface='opaque; see annotation',
                                      name='', kind='annotated opaque storage', scope=scope, source=compact(line)))
        for m in re.finditer(r'(?:reinterpret_cast|static_cast)\s*<\s*(' + TYPE + r')\s*\*\s*\*', src.clean):
            line = src.line(m.start())
            crossings.append(dict(file=src.path, line=line, interface=canonical(m[1]), name='',
                                  kind='raw pointer overlay/cast', scope=scope,
                                  source=compact(src.source_lines[line-1])))
        for m in re.finditer(r'\bvoid\s*\*\s*(?:const\s+)?(\w+)(?:\s*\[[^\]]*\])?\s*;', src.clean):
            i = bisect.bisect_left(src.starts, m.start())
            sc = src.scopes[i]
            if sc and sc[-1] in src.class_scopes:
                line = src.line(m.start())
                crossings.append(dict(file=src.path, line=line, interface='opaque; requires owner review',
                                      name=src.class_scopes[sc[-1]] + '::' + m[1],
                                      kind='opaque member candidate', scope=scope,
                                      source=compact(src.source_lines[line-1])))
    crossings.sort(key=lambda r: (r['file'], r['line'], r['kind']))
    write_csv(opts.out / 'd3d9_constants.csv', enums, ['file', 'line', 'token', 'scope', 'source'])
    write_csv(opts.out / 'd3d9_crossings.csv', crossings,
              ['file', 'line', 'interface', 'name', 'kind', 'scope', 'source'])
    inside = [r for r in rows if r['scope'] == 'renderer-tree']
    outside = [r for r in rows if r['scope'] == 'outside']
    builder = [r for r in inside if '/TextureAtlasBuilder/' in r['file']]
    unresolved = [r for r in inside if r['resolved'] == 'no']
    member_keys = collections.Counter((r['file'], r['line'], r['method'])
                                      for r in inside if r['kind'] == 'member')
    syntactic_members = collections.Counter()
    slot_count = 0
    for src in sources:
        if not src.path.startswith(ROOTS):
            continue
        slot_count += len(re.findall(r'\bd3dxSlot\s*<', src.clean))
        for call in re.finditer(r'(?:->|\.)\s*([A-Z]\w*)\s*\(', src.clean):
            syntactic_members[(src.path, src.line(call.start(1)), call[1])] += 1
    unmatched = sorted((syntactic_members - member_keys).elements())
    # [CHOSEN, not recovered] PR #55 retired this hand-built import library in
    # favor of the installed SDK. Missing historical input disables this check,
    # not the source inventory; never report an empty manifest as verified coverage.
    import_manifest = ROOT / 'Code/RendDX9Abi/D3dx9_25.def'
    imports = set(re.findall(r'^\s+(D3DX\w+)\s*$', import_manifest.read_text(), re.M)) if import_manifest.is_file() else set()
    missing_imports = sorted(imports - {r['method'] for r in inside})
    coverage = dict(unmatched_capitalized_member_calls=unmatched,
                    d3dx_slot_syntax=slot_count,
                    d3dx_slot_rows=sum(r['kind'] == 'effect-slot' for r in inside),
                    d3dx_import_manifest_available=import_manifest.is_file(),
                    d3dx_import_names=len(imports) if import_manifest.is_file() else None,
                    imports_without_call_sites=missing_imports if import_manifest.is_file() else None)
    (opts.out / 'coverage.json').write_text(json.dumps(coverage, indent=2, sort_keys=True) + '\n')
    sample = random.Random(1509).sample(inside, min(20, len(inside)))
    write_csv(opts.out / 'spot_checks.csv', sample, fields)
    srcmap = {s.path: s for s in sources}
    excerpts = []
    for r in sample:
        lines = srcmap[r['file']].text.splitlines()
        lo, hi = max(0, r['line'] - 3), min(len(lines), r['line'] + 4)
        excerpts += [f"{r['file']}:{r['line']} {r['interface']}::{r['method']}"]
        excerpts += [f'{i+1}: {lines[i]}' for i in range(lo, hi)] + ['']
    (opts.out / 'spot_checks.txt').write_text('\n'.join(excerpts), encoding='utf-8')
    manifest = {'roots': ROOTS, 'files': {s.path: hashlib.sha256(s.text.encode()).hexdigest() for s in sources},
                'renderer_calls': len(inside), 'outside_calls': len(outside),
                'unresolved_renderer': len(unresolved), 'sample_seed': 1509}
    (opts.out / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    report = ["# D3D9 与 D3DX 源码清单", '',
              "[CHOSEN, not recovered] 这是为仓库所有者要求的 macOS 移植提供规划依据的只读工具。清单记录当前源码，"
              "不用于证明二进制行为已还原或路径已经执行。", '',
              "在仓库根目录运行 `python3 tools/macos/d3d9_inventory.py` 即可复现。"
              "只需 Python 3 标准库，无需 SDK、编译器、游戏内容或网络。输出可重复生成，不含时间戳。"
              "`out/inventory/manifest.json` 记录输入哈希。CSV 中的参数保留统一空白格式后的完整源码表达式，"
              "包括数字字面量、类型转换和枚举名。其他列保留接收对象、分发方式和范围。", '',
              "## 范围与解读方式", '',
              "本次指定的目录树包括 " + ', '.join('`' + p + '`' for p in ROOTS) + "。头文件、内联函数体和未生效的 Windows 或编辑器分支按源码位置各计一次。TextureAtlasBuilder 也在指定目录中，"
                                                                              "但它是独立的 DLL，其中的调用点不能算作当前 RendDX9.dll 的导入项。"
                                                                              "各映像的清单见 `Code/Build/renddx9.cmd`、"
                                                                              "`Code/Build/textureatlasbuilder.cmd` 和 `CMakeLists.txt` 中的 `BF2_RENDDX9_STATIC_SOURCES`。"
                                                                              "另外单独扫描和列出 `Code/` 中其他提及 D3D/D3DX 类型的文件，涵盖编辑器、测试和第三方代码。", '',
              "扫描器先去除注释和字符串，再配对圆括号和索引括号，识别类型声明、显式转换、无歧义的成员名及函数返回值。跨文件声明即使无歧义，"
              "也只提供词法证据，重载解析未经编译器验证。不会仅凭方法名猜测接口。接收对象未知的候选 COM 方法保留为 `unresolved`，"
              "其中可能有引擎方法。`IUnknown` 调用保留声明类型，无法据此确定实际持有的 D3D 资源。"
              "统计包含 D3DX 槽位适配器和通过名称或原始槽位直接分发的 CommitChanges。动态槽位分发保留为未解析。"
              "模板在实际分发函数体处计数，各实例不重复统计。词法清单无法排除任意别名、宏或原始虚表中另有 GPU 调用的可能。", '',
              f'**指定目录树共 {len(inside)} 次调用，其中 '
              f'{sum(r in d3d for r in inside)} 次为 D3D9 调用或候选，'
              f'{sum(r in d3dx for r in inside)} 次为 D3DX 调用，{len(unresolved)} 次未解析。** '
              f'范围外有 {len(outside)} 次调用或候选。已扫描 {len(sources)} 个文件。', '',
              table(["指定目录树内按映像划分", '位置数'],
                    [("RendDX9 源文件、头文件及内联代码中的位置", len(inside)-len(builder)),
                     ("同级 DLL TextureAtlasBuilder", len(builder))]), '',
              "## 按接口统计", '', table(['接口', '位置数'], counts(inside, lambda r: r['interface'])), '',
              "没有发现对 `IDirect3DStateBlock9`、`IDirect3DVertexShader9`、"
              "`IDirect3DVolume9`、`ID3DXFont` 或 `ID3DXSprite` 的直接调用。着色器的创建、"
              "绑定以及通用 IUnknown 释放仍属于适配边界。没有直接调用并不意味着不存在这类资源。", '',
              "## 按方法名统计", '', table(['方法', '位置数'], counts(inside, lambda r: r['method'])), '',
              "## 按接口和方法统计", '', table(['接口::方法', '位置数'], counts(inside, lambda r: r['interface'] + '::' + r['method'])), '',
              "## 状态、格式及其他适配边界常量", '',
              "以下统计指定目录树内代码记号的出现次数，涵盖表格、声明及非 COM 包装调用。运行时的状态切换次数另计。"
              "`d3d9_constants.csv` 记录每次出现的位置和源码行，调用 CSV 保留数值或变量参数。"
              "不得因缺少枚举名称而丢弃数字状态 ID 或厂商 FOURCC 值。"
              "补充文件 `d3d9_wrapper_calls.csv` 保留引擎现有的状态、绘制和锁定转发辅助函数处的参数（不计入 COM 总数）。"
              "许多数值状态 ID、标志和图元类型来自这些位置。", '']
    for title, prefix in [("渲染状态", 'D3DRS_'), ('格式', 'D3DFMT_'),
                          ("采样器状态", 'D3DSAMP_'), ("纹理阶段状态", 'D3DTSS_'),
                          ('内存池', 'D3DPOOL_'), ('用法', 'D3DUSAGE_'), ('锁定', 'D3DLOCK_'),
                          ("图元类型", 'D3DPT_'), ("声明类型", 'D3DDECLTYPE_'),
                          ("声明用途", 'D3DDECLUSAGE_')]:
        values = [e for e in enums if e['scope'] == 'renderer-tree' and e['token'].startswith(prefix)]
        report += ['### ' + title, '', table(['记号', "出现次数"], counts(values, lambda e: e['token'])), '']
    report += ["## D3DX 分组", '']
    group_names = {
        'texture loading': '纹理加载',
        'math': '数学',
        'mesh': '网格',
        'effect': '效果',
        'font/sprite': '字体及精灵',
        'other': '其他',
    }
    for category in ('texture loading', 'math', 'mesh', 'effect', 'font/sprite', 'other'):
        values = [r for r in inside if r in d3dx and group(r) == category]
        report += [f'### {group_names[category]}（{len(values)} 个位置）', '', table(['方法', '位置数'], counts(values, lambda r: r['interface'] + '::' + r['method'])), '']
    report += ["## 调用点最多的文件", '', table(['文件', '位置数'], counts(inside, lambda r: r['file'])[:25]), '',
               "## 跨边界的原始指针", '',
               "这些声明标示了移植边界，是否逐一导出仍需确认。完整的 `d3d9_crossings.csv` 包括参数、返回值、存储位置、"
               "带注释的不透明字段、所有空类型指针成员候选和指针叠加视图。头文件中的接口在所属翻译单元之外可见。"
               "翻译单元私有结构和偏移视图仍须统一资源表示。不透明候选包括引擎指针和虚表，需要负责人审查，不能一律视为 GPU 资源。"
               "通过整数编码存储的指针无法仅靠词法分析穷尽其类型。", '',
               "主要共享约定包括 `RendDX9/Texture.h` 中的 `EngineTexture::baseTexture` 和 `TextureLockRecord::staging`、"
               "`RendDX9/RendDX9Base.h` 中的 `RendDX9Base::d3d9/device` 及带类型的状态和缓冲区辅助函数参数，"
               "以及 `RaStreamDataEditable` 的顶点和索引缓冲区字段。"
               "翻译单元内部的边界包括 `VertexBuffer::buffer`、`IndexBuffer::buffer`、顶点声明、查询、"
               "渲染表面和深度表面，以及已编译效果的不透明句柄。`StateManager::streamVB`、`indices`、"
               "`vertexDecl`、`vertexShader` 和 `pixelShader` 用 void 指针保存资源镜像。"
               "纹理的 `StateCell` 值通过整数字存储原始纹理引用（见 `blockCopyTextureRef` 及重置和弹栈遍历）。"
               "更改 Metal 资源表示之前，Windows 后端必须保留这些引用操作。"
               "`IRenderer` 和 `IRenderView` 仍有按位置标识的未解析槽位，仅凭声明无法排除其他不透明的跨界引用。"
               "`RendDX9Base.h::renderDevice()` 也以 `void*` 返回设备。"
               "该辅助函数的不透明返回值须与带类型或执行转换的调用方一起迁移。", '',
               table(['位置', '类型', "名称 / 类别", '源码'],
                     [(f"{r['file']}:{r['line']}", r['interface'], r['name'] or r['kind'], r['source'])
                      for r in crossings if r['scope'] == 'renderer-tree' and r['kind'] != 'opaque member candidate']), '',
               "其他未标明类型的成员候选（包括上文的状态镜像）在 `d3d9_crossings.csv` 中列为 `opaque member candidate`。", '',
               "## 指定目录树之外的其他源文件", '',
               table(['文件', "调用或候选", '用途'],
                     [(s.path, sum(r['file'] == s.path for r in outside),
                       '第三方' if '/External/' in s.path else '测试或工具' if s.path.startswith(('Code/Tests/', 'Code/Build/', 'Code/Tools/')) else "引擎或共享代码")
                      for s in sources if not s.path.startswith(ROOTS)]), '',
               "所有上表均不计入范围外的调用点。在两份调用 CSV 中按 `scope=outside` 筛选即可查看。", '',
               "## 建议的适配边界分组", '',
               "先在 Windows D3D9 后端中逐一保留列出的调用及参数，确保一一对应。分组仅用于组织代码，不授权移除继承的 COM 操作、"
               "修改生命周期、合并调用、更改标志或替换效果行为。验证 Windows 包装层后再处理 Metal。", '']
    proposed = collections.defaultdict(set)
    for r in inside:
        name, it = r['method'], r['interface']
        if it.startswith('ID3DX') or it == 'D3DX free':
            cat = 'effects' if 'Effect' in it or 'Effect' in name else 'D3DX helpers (' + group(r) + ')'
        elif re.search(r'Lock|Unlock', name):
            cat = 'lock/unlock'
        elif re.search(r'RenderTarget|DepthStencil|BackBuffer|SwapChain|Surface|StretchRect|ColorFill|Viewport|Scissor|Clear', name):
            cat = 'render targets'
        elif 'Declaration' in name or 'FVF' in name:
            cat = 'declarations'
        elif re.search(r'Draw|BeginScene|EndScene|Present', name):
            cat = 'draws'
        elif 'Query' in it or 'Query' in name or name in {'Issue', 'GetData'}:
            cat = 'queries'
        elif name.startswith(('Set', 'Get')) and re.search(r'State|Shader|Stream|Indices|Texture|Transform|Clip|Light|Material', name):
            cat = 'state'
        else:
            cat = 'resources, lifetime and device lifecycle'
        proposed[cat].add(it + '::' + name)
    labels = {
        'lock/unlock': '锁定与解锁',
        'render targets': '渲染目标',
        'declarations': '声明',
        'draws': '绘制',
        'queries': '查询',
        'state': '状态',
        'resources, lifetime and device lifecycle': '资源、生命周期与设备管理',
        'effects': '效果',
    }
    labels.update({'D3DX helpers (' + key + ')': 'D3DX 辅助函数（' + value + '）' for key, value in group_names.items()})
    report += [table(['分组', "实际观察到的方法"], [(labels[k], ', '.join(sorted(v))) for k, v in sorted(proposed.items())]), '',
               "## 自检与局限", '',
               f'独立语法交叉检查发现 {len(unmatched)} 个未匹配的大写字母开头的成员调用'
               f'点，{slot_count} 处原始 `d3dxSlot`，对应 '
               f'{coverage["d3dx_slot_rows"]} 行分发记录。' +
               (f'{len(imports)} 个名称见于 `D3dx9_25.def`，其中 {len(missing_imports)} 个在源码中没有调用点。'
                if import_manifest.is_file() else
                "无法检查 D3DX 导入清单。`D3dx9_25.def` 已停用，改用 SDK 导入库。") +
               "详见 `coverage.json`。这些检查能发现提取遗漏，但无法确定不透明接收对象的类型。", '',
               f'{len(unresolved)} 个指定目录树内的位置尚未解析。'
               '下表按固定顺序列出 10 个示例，不足 10 个时全部列出。', '',
               table(['位置', '接收对象', '方法', '参数'],
                     [(f"{r['file']}:{r['line']}", r['receiver'], r['method'], r['args_summary']) for r in unresolved[:10]]), '',
               "使用 Python `random.Random(1509)` 从指定目录树排序后的记录中无放回抽取 20 行。"
               "样本保存在 `spot_checks.csv`，带行号的源码摘录在 `spot_checks.txt`。"
               "审查结果见 `docs/macos-r0-d3d9-inventory.md`。抽样检查的是准确度，不能证明没有漏检。"
               "对 `df2262e` 源码快照的人工审查表明，20 行的位置、接收对象接口、方法和参数均匹配。审查仅适用于该基线，输入变化后应重做。", '',
               table(['位置', '接口::方法', '已解析'],
                     [(f"{r['file']}:{r['line']}", r['interface'] + '::' + r['method'], r['resolved']) for r in sample]), '',
               "未更改引擎源码。此处不声称已完成二进制还原、渲染器构建、GPU 执行、Windows 包装层验证、服务器测试或 Metal 渲染。", '']
    opts.report.parent.mkdir(parents=True, exist_ok=True)
    opts.report.write_text('\n'.join(report), encoding='utf-8')
    print(json.dumps(dict(renderer=len(inside), d3d9=sum(r in d3d for r in inside),
                          d3dx=sum(r in d3dx for r in inside), unresolved=len(unresolved),
                          outside=len(outside), seconds=round(time.monotonic()-start, 3)), sort_keys=True))


if __name__ == '__main__':
    main()
