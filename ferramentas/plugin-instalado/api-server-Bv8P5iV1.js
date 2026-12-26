import { r as e } from "./rolldown-runtime-DzEf5VTz.js";
import { l as t, n, o as r, r as i, t as a } from "./utils-BDvyb9A0.js";
import { t as o } from "./prompt-options-bbeqvPIQ.js";
import { n as s, t as c } from "./song-controls-BWC43iZY.js";
import { a as l, n as u, t as d } from "./song-info-BP9ADCSn.js";
import { t as f } from "./wrapper-D1WyxQL_.js";
import { a as p, c as m, d as ee, f as te, i as ne, l as re, n as ie, o as ae, r as oe, s as se, t as ce, u as h } from "./cors-LKwN0HiW.js";
import { $ as le, $n as ue, $r as de, $t as fe, A as pe, An as me, Ar as he, At as g, B as ge, Bn as _e, Br as ve, Bt as ye, C as be, Ci as _, Cn as xe, Cr as Se, Ct as Ce, D as we, Dn as Te, Dr as Ee, Dt as De, E as Oe, En as ke, Er as Ae, Et as je, F as Me, Fn as Ne, Fr as Pe, Ft as Fe, G as Ie, Gn as Le, Gr as Re, Gt as ze, H as Be, Hn as Ve, Hr as He, Ht as Ue, I as We, In as Ge, Ir as Ke, It as qe, J as Je, Jn as Ye, Jr as Xe, Jt as Ze, K as Qe, Kn as $e, Kr as et, Kt as tt, L as nt, Ln as rt, Lr as it, Lt as at, M as ot, Mn as st, Mr as ct, Mt as lt, N as ut, Nn as dt, Nr as ft, Nt as pt, O as mt, On as ht, Or as gt, Ot as _t, P as vt, Pn as yt, Pr as bt, Pt as xt, Q as St, Qn as Ct, Qr as wt, Qt as Tt, R as Et, Rn as v, Rr as Dt, Rt as Ot, S as kt, Si as At, Sn as jt, Sr as Mt, St as Nt, T as Pt, Tn as y, Tr as Ft, Tt as It, U as Lt, Un as Rt, Ur as zt, Ut as Bt, V as Vt, Vn as Ht, Vr as Ut, Vt as Wt, W as Gt, Wn as Kt, Wr as qt, Wt as Jt, X as Yt, Xn as Xt, Xr as Zt, Xt as Qt, Y as $t, Yn as en, Yr as tn, Yt as nn, Z as rn, Zn as an, Zr as on, Zt as sn, _ as cn, _i as ln, _n as un, _r as dn, _t as fn, a as pn, ai as mn, an as hn, ar as gn, at as _n, b as vn, bi as yn, bn, br as xn, bt as Sn, c as Cn, ci as wn, cn as Tn, cr as En, ct as Dn, d as On, di as kn, dn as An, dr as jn, dt as Mn, ei as Nn, en as Pn, er as Fn, et as In, f as Ln, fi as Rn, fn as zn, fr as Bn, ft as Vn, g as Hn, gi as Un, gn as Wn, gr as Gn, gt as Kn, h as qn, hi as Jn, hn as Yn, hr as Xn, ht as Zn, i as Qn, ii as $n, in as er, ir as tr, it as nr, j as rr, jn as ir, jr as ar, jt as or, k as sr, kn as cr, kr as lr, kt as ur, l as dr, li as fr, ln as pr, lr as mr, lt as hr, m as gr, mi as _r, mn as vr, mr as yr, mt as br, n as xr, ni as Sr, nn as Cr, nr as wr, nt as Tr, o as Er, oi as Dr, on as Or, or as kr, ot as Ar, p as jr, pi as Mr, pn as Nr, pr as Pr, pt as Fr, q as Ir, qn as Lr, qr as Rr, qt as zr, r as Br, ri as Vr, rn as Hr, rr as Ur, rt as Wr, s as Gr, si as Kr, sn as qr, sr as Jr, st as Yr, t as Xr, ti as Zr, tn as Qr, tr as $r, tt as ei, u as ti, ui as ni, un as ri, ur as ii, ut as ai, v as oi, vi as si, vn as ci, vr as li, vt as ui, w as di, wn as b, wr as fi, wt as pi, x as mi, xi as hi, xn as gi, xr as _i, xt as vi, y as yi, yi as bi, yn as xi, yr as Si, yt as x, z as Ci, zn as wi, zr as Ti, zt as Ei } from "./schemas-DUccwgrf.js";
import { readFileSync as Di } from "node:fs";
import { app as Oi, dialog as S, ipcMain as C } from "electron";
import ki from "custom-electron-prompt";
import { createServer as Ai } from "node:http";
import { createServer as ji } from "node:https";
//#region node_modules/.pnpm/hono@4.12.27/node_modules/hono/dist/helper/html/index.js
var Mi = (e, ...t) => {
	let n = [""];
	for (let r = 0, i = e.length - 1; r < i; r++) {
		n[0] += e[r];
		let i = Array.isArray(t[r]) ? t[r].flat(Infinity) : [t[r]];
		for (let e = 0, t = i.length; e < t; e++) {
			let t = i[e];
			if (typeof t == "string") oe(t, n);
			else if (typeof t == "number") n[0] += t;
			else if (typeof t == "boolean" || t == null) continue;
			else if (typeof t == "object" && t.isEscaped) if (t.callbacks) n.unshift("", t);
			else {
				let e = t.toString();
				e instanceof Promise ? n.unshift("", e) : n[0] += e;
			}
			else t instanceof Promise ? n.unshift("", t) : oe(t.toString(), n);
		}
	}
	return n[0] += e.at(-1), n.length === 1 ? "callbacks" in n ? ne(p(ne(n[0], n.callbacks))) : ne(n[0]) : ae(n, n.callbacks);
}, w = {
	STRING_ARRAY: "string_array",
	STRING: "string",
	JSON_STRING: "json_string",
	RAW: "raw"
}, Ni = {
	configUrl: w.STRING,
	deepLinking: w.RAW,
	presets: w.STRING_ARRAY,
	plugins: w.STRING_ARRAY,
	spec: w.JSON_STRING,
	url: w.STRING,
	urls: w.JSON_STRING,
	layout: w.STRING,
	docExpansion: w.STRING,
	maxDisplayedTags: w.RAW,
	operationsSorter: w.RAW,
	requestInterceptor: w.RAW,
	responseInterceptor: w.RAW,
	persistAuthorization: w.RAW,
	defaultModelsExpandDepth: w.RAW,
	defaultModelExpandDepth: w.RAW,
	defaultModelRendering: w.STRING,
	displayRequestDuration: w.RAW,
	filter: w.RAW,
	showExtensions: w.RAW,
	showCommonExtensions: w.RAW,
	queryConfigEnabled: w.RAW,
	displayOperationId: w.RAW,
	tagsSorter: w.RAW,
	onComplete: w.RAW,
	syntaxHighlight: w.JSON_STRING,
	tryItOutEnabled: w.RAW,
	requestSnippetsEnabled: w.RAW,
	requestSnippets: w.JSON_STRING,
	oauth2RedirectUrl: w.STRING,
	showMutabledRequest: w.RAW,
	request: w.JSON_STRING,
	supportedSubmitMethods: w.JSON_STRING,
	validatorUrl: w.STRING,
	withCredentials: w.RAW,
	modelPropertyMacro: w.RAW,
	parameterMacro: w.RAW
}, Pi = (e) => Object.entries(e).map(([e, t]) => {
	let n = e;
	if (!Ni[n] || t === void 0) return "";
	switch (Ni[n]) {
		case w.STRING: return `${n}: '${t}'`;
		case w.STRING_ARRAY: return Array.isArray(t) ? `${n}: [${t.map((e) => `${e}`).join(",")}]` : "";
		case w.JSON_STRING: return `${n}: ${JSON.stringify(t)}`;
		case w.RAW: return `${n}: ${t}`;
		default: return "";
	}
}).filter((e) => e !== "").join(","), Fi = "https://cdn.jsdelivr.net/npm", Ii = ({ baseUrl: e = Fi, version: t }) => {
	let n = `${e.replace(/\/$/, "")}/swagger-ui-dist${t === void 0 ? "" : `@${t}`}`;
	return {
		css: [`${n}/swagger-ui.css`],
		js: [`${n}/swagger-ui-bundle.js`]
	};
}, Li = ({ baseUrl: e, version: t, ...n }) => {
	let r = Ii({
		baseUrl: e,
		version: t
	});
	if (n.manuallySwaggerUIHtml) return n.manuallySwaggerUIHtml(r);
	let i = Pi(n);
	return `
    <div>
      <div id="swagger-ui"></div>
      ${r.css.map((e) => Mi`<link rel="stylesheet" href="${e}" />`)}
      ${r.js.map((e) => Mi`<script src="${e}" crossorigin="anonymous"><\/script>`)}
      <script>
        window.onload = () => {
          window.ui = SwaggerUIBundle({
            dom_id: '#swagger-ui',${i},
          })
        }
      <\/script>
    </div>
  `;
}, Ri = (e) => async (t) => {
	let n = e?.title ?? "SwaggerUI";
	return t.html(`
      <!doctype html>
      <html lang="en">
        <head>
          <meta charset="utf-8" />
          <meta name="viewport" content="width=device-width, initial-scale=1" />
          <meta name="description" content="SwaggerUI" />
          <title>${n}</title>
        </head>
        <body>
          ${Li(e)}
        </body>
      </html>
    `);
};
//#endregion
//#region node_modules/.pnpm/@asteasolutions+zod-to-openapi@8.5.0_zod@4.4.3/node_modules/@asteasolutions/zod-to-openapi/dist/index.mjs
/******************************************************************************
Copyright (c) Microsoft Corporation.

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY
AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM
LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR
OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR
PERFORMANCE OF THIS SOFTWARE.
***************************************************************************** */
function T(e, t) {
	var n = {};
	for (var r in e) Object.prototype.hasOwnProperty.call(e, r) && t.indexOf(r) < 0 && (n[r] = e[r]);
	if (e != null && typeof Object.getOwnPropertySymbols == "function") for (var i = 0, r = Object.getOwnPropertySymbols(e); i < r.length; i++) t.indexOf(r[i]) < 0 && Object.prototype.propertyIsEnumerable.call(e, r[i]) && (n[r[i]] = e[r[i]]);
	return n;
}
var zi = {
	ZodAny: "any",
	ZodArray: "array",
	ZodBigInt: "bigint",
	ZodBoolean: "boolean",
	ZodDefault: "default",
	ZodPrefault: "prefault",
	ZodTransform: "transform",
	ZodEnum: "enum",
	ZodIntersection: "intersection",
	ZodLazy: "lazy",
	ZodLiteral: "literal",
	ZodNever: "never",
	ZodNull: "null",
	ZodNullable: "nullable",
	ZodNumber: "number",
	ZodNonOptional: "nonoptional",
	ZodObject: "object",
	ZodOptional: "optional",
	ZodPipe: "pipe",
	ZodReadonly: "readonly",
	ZodRecord: "record",
	ZodString: "string",
	ZodTuple: "tuple",
	ZodType: "type",
	ZodUnion: "union",
	ZodDiscriminatedUnion: "union",
	ZodUnknown: "unknown",
	ZodVoid: "void",
	ZodDate: "date",
	ZodTemplateLiteral: "template_literal"
};
function E(e, t) {
	return (Array.isArray(t) ? t : [t]).some((t) => {
		let n = e?.def?.type === zi[t];
		return t === "ZodDiscriminatedUnion" ? n && "discriminator" in e.def : n;
	});
}
function D(e) {
	return e && "def" in e;
}
/**
* The schema.isNullable() is deprecated. This is the suggested replacement
* as this was how isNullable operated beforehand.
*/
function O(e) {
	return e.safeParse(null).success;
}
/**
* The schema.isOptional() is deprecated. This is the suggested replacement
* as this was how isOptional operated beforehand.
*/
function Bi(e) {
	return e.safeParse(void 0).success;
}
var Vi = class {
	constructor() {
		this._map = new Map(), this._idmap = new Map();
	}
	add(e, ...t) {
		let n = t[0];
		if (this._map.set(e, n), n && typeof n == "object" && "id" in n) {
			if (this._idmap.has(n.id)) throw Error(`ID ${n.id} already exists in the registry`);
			this._idmap.set(n.id, e);
		}
		return this;
	}
	clear() {
		return this._map = new Map(), this._idmap = new Map(), this;
	}
	remove(e) {
		let t = this._map.get(e);
		return t && typeof t == "object" && "id" in t && this._idmap.delete(t.id), this._map.delete(e), this;
	}
	get(e) {
		let t = e._zod.parent;
		if (t) {
			let n = { ...this.get(t) ?? {} };
			return delete n.id, {
				...n,
				...this._map.get(e)
			};
		}
		return this._map.get(e);
	}
	has(e) {
		return this._map.has(e);
	}
};
function Hi() {
	return new Vi();
}
function k(e, t) {
	if (e == null || t == null) return e === t;
	if (e === t || e.valueOf() === t.valueOf()) return !0;
	if (Array.isArray(e) && (!Array.isArray(t) || e.length !== t.length) || !(e instanceof Object) || !(t instanceof Object)) return !1;
	let n = Object.keys(e);
	return Object.keys(t).every((e) => n.indexOf(e) !== -1) && n.every((n) => k(e[n], t[n]));
}
var Ui = class {
	constructor() {
		this.buckets = new Map();
	}
	put(e) {
		let t = this.hashCodeOf(e), n = this.buckets.get(t);
		if (!n) {
			this.buckets.set(t, [e]);
			return;
		}
		n.some((t) => k(t, e)) || n.push(e);
	}
	contains(e) {
		let t = this.hashCodeOf(e), n = this.buckets.get(t);
		return n ? n.some((t) => k(t, e)) : !1;
	}
	values() {
		return [...this.buckets.values()].flat();
	}
	stats() {
		let e = 0, t = 0, n = 0;
		for (let r of this.buckets.values()) e += 1, t += r.length, r.length > 1 && (n += 1);
		let r = e / t;
		return {
			totalBuckets: e,
			collisions: n,
			totalValues: t,
			hashEffectiveness: r
		};
	}
	hashCodeOf(e) {
		let t = 0;
		if (Array.isArray(e)) {
			for (let n = 0; n < e.length; n++) t ^= this.hashCodeOf(e[n]) * n;
			return t;
		}
		if (typeof e == "string") {
			for (let n = 0; n < e.length; n++) t ^= e.charCodeAt(n) * n;
			return t;
		}
		if (typeof e == "number") return e;
		if (typeof e == "object") for (let [n, r] of Object.entries(e)) t ^= this.hashCodeOf(n) + this.hashCodeOf(r ?? "");
		return t;
	}
};
function A(e) {
	return e === void 0;
}
function j(e, t) {
	let n = {};
	return Object.entries(e).forEach(([e, r]) => {
		n[e] = t(r);
	}), n;
}
function Wi(e, t) {
	let n = {};
	return Object.entries(e).forEach(([e, r]) => {
		t.some((t) => t === e) || (n[e] = r);
	}), n;
}
function M(e, t) {
	let n = {};
	return Object.entries(e).forEach(([e, r]) => {
		t(r, e) || (n[e] = r);
	}), n;
}
function Gi(e) {
	return e.filter((e) => !A(e));
}
var N = k;
function Ki(e) {
	let t = new Ui();
	return e.forEach((e) => t.put(e)), [...t.values()];
}
function qi(e) {
	return typeof e == "string";
}
function Ji(e) {
	return Object.fromEntries(Object.entries(e).sort(([e], [t]) => e.localeCompare(t)));
}
/**
* @deprecated This is not really deprecated but this should always be used with
* caution. Using it may alter the behavior of the library and the generated schemas.
*/
var Yi = Hi(), P = class {
	static collectMetadata(e, t) {
		let n = this.getMetadataFromRegistry(e), r = Object.assign(Object.assign({}, n?._internal), t?._internal), i = Object.assign(Object.assign({}, n?.param), t?.param), a = Object.assign(Object.assign(Object.assign(Object.assign({}, Object.keys(r).length > 0 ? { _internal: r } : {}), n), t), Object.keys(i).length > 0 ? { param: i } : {});
		if (E(e, [
			"ZodOptional",
			"ZodNullable",
			"ZodDefault",
			"ZodPrefault",
			"ZodReadonly",
			"ZodNonOptional"
		]) && D(e._zod.def.innerType)) return this.collectMetadata(e._zod.def.innerType, a);
		if (E(e, "ZodPipe")) {
			let t = e._zod.def.in, n = e._zod.def.out;
			if (E(t, "ZodTransform") && D(n)) return this.collectMetadata(n, a);
			if (D(t)) return this.collectMetadata(t, a);
		}
		return a;
	}
	/**
	* @deprecated Use one of `getOpenApiMetadata` or `getInternalMetadata` instead
	*/
	static getMetadata(e) {
		return this.collectMetadata(e);
	}
	static getOpenApiMetadata(e) {
		let t = this.collectMetadata(e) ?? {}, { _internal: n } = t;
		return T(t, ["_internal"]);
	}
	static getInternalMetadata(e) {
		return this.collectMetadata(e)?._internal;
	}
	static getParamMetadata(e) {
		let t = this.collectMetadata(e);
		return Object.assign(Object.assign({}, t), { param: Object.assign(Object.assign({}, t?.description ? { description: t.description } : {}), t?.param) });
	}
	/**
	* A method that omits all custom keys added to the regular OpenAPI
	* metadata properties
	*/
	static buildSchemaMetadata(e) {
		return M(Wi(e, ["param", "_internal"]), A);
	}
	static buildParameterMetadata(e) {
		return M(e, A);
	}
	static applySchemaMetadata(e, t) {
		return M(Object.assign(Object.assign({}, e), this.buildSchemaMetadata(t)), A);
	}
	static getRefId(e) {
		return this.getInternalMetadata(e)?.refId;
	}
	static unwrapChained(e) {
		return this.unwrapUntil(e);
	}
	static getDefaultValue(e) {
		return (this.unwrapUntil(e, "ZodDefault") ?? this.unwrapUntil(e, "ZodPrefault"))?._zod.def.defaultValue;
	}
	static unwrapUntil(e, t) {
		if (t && E(e, t)) return e;
		if (E(e, [
			"ZodOptional",
			"ZodNullable",
			"ZodDefault",
			"ZodPrefault",
			"ZodReadonly",
			"ZodNonOptional"
		]) && D(e._zod.def.innerType)) return this.unwrapUntil(e._zod.def.innerType, t);
		if (E(e, "ZodPipe")) {
			let n = e._zod.def.in, r = e._zod.def.out;
			if (E(n, "ZodTransform") && D(r)) return this.unwrapUntil(r, t);
			if (D(n)) return this.unwrapUntil(n, t);
		}
		return t ? void 0 : e;
	}
	static getMetadataFromInternalRegistry(e) {
		return Yi.get(e);
	}
	static getMetadataFromRegistry(e) {
		let t = this.getMetadataFromInternalRegistry(e), n = e.meta();
		if (!t) return n;
		let { _internal: r } = t, i = T(t, ["_internal"]), a = n ?? {}, { id: o, title: s } = a, c = T(a, ["id", "title"]);
		return Object.assign(Object.assign(Object.assign({ _internal: Object.assign(Object.assign({}, o ? { refId: o } : {}), r) }, i), s ? { description: s } : {}), c);
	}
	static setMetadataInRegistry(e, t) {
		Yi.add(e, t);
	}
};
function F(e, t) {
	let n = e[t];
	typeof n == "function" && (e[t] = function(...e) {
		let t = n.apply(this, e), r = P.getMetadataFromRegistry(this);
		return r && P.setMetadataInRegistry(t, r), t;
	});
}
function Xi(e) {
	e.ZodType.prototype.openapi === void 0 && (e.ZodType.prototype.openapi = function(...e) {
		let { refId: t, metadata: n, options: r } = Zi(...e), i = n ?? {}, { param: a } = i, o = T(i, ["param"]), s = P.getMetadataFromRegistry(this) ?? {}, { _internal: c } = s, l = T(s, ["_internal"]), u = Object.assign(Object.assign(Object.assign({}, c), r), t ? { refId: t } : void 0), d = Object.assign(Object.assign(Object.assign({}, l), o), l?.param || a ? { param: Object.assign(Object.assign({}, l?.param), a) } : void 0), f = new this.constructor(this._def);
		function p(e) {
			P.setMetadataInRegistry(e, Object.assign(Object.assign({}, Object.keys(u).length > 0 ? { _internal: u } : void 0), d));
		}
		if (p(f), E(f, "ZodLazy") && p(this), E(f, "ZodObject")) {
			let e = P.getMetadataFromRegistry(f), t = f.extend;
			f.extend = function(...n) {
				let r = t.apply(f, n), i = e ?? {}, { _internal: a } = i, o = T(i, ["_internal"]);
				return P.setMetadataInRegistry(r, { _internal: { extendedFrom: a?.refId ? {
					refId: a.refId,
					schema: f
				} : a?.extendedFrom } }), r.openapi(o);
			}, F(f, "catchall");
		}
		F(f, "optional"), F(f, "nullable"), F(f, "default"), F(f, "transform"), F(f, "refine"), F(f, "length"), F(f, "min"), F(f, "max");
		let m = f.meta;
		return f.meta = function(...e) {
			let t = m.apply(this, e);
			if (e[0]) {
				let n = P.getMetadataFromInternalRegistry(this);
				n && P.setMetadataInRegistry(t, Object.assign(Object.assign({}, n), e[0]));
			}
			return t;
		}, f;
	});
}
function Zi(e, t, n) {
	return typeof e == "string" ? {
		refId: e,
		metadata: t,
		options: n
	} : {
		refId: void 0,
		metadata: e,
		options: t
	};
}
function Qi(e) {
	return M(P.getOpenApiMetadata(e) ?? {}, A);
}
var $i = class {
	constructor(e) {
		this.parents = e, this._definitions = [];
	}
	get definitions() {
		return [...this.parents?.flatMap((e) => e._definitions) ?? [], ...this._definitions];
	}
	/**
	* Registers a new component schema under /components/schemas/${name}
	*/
	register(e, t) {
		let n = this.schemaWithRefId(e, t);
		return this._definitions.push({
			type: "schema",
			schema: n
		}), n;
	}
	/**
	* Registers a new parameter schema under /components/parameters/${name}
	*/
	registerParameter(e, t) {
		let n = this.schemaWithRefId(e, t), r = P.getOpenApiMetadata(n) ?? {}, i = n.openapi(Object.assign(Object.assign({}, r), { param: Object.assign(Object.assign({}, r?.param), { name: r?.param?.name ?? e }) }));
		return this._definitions.push({
			type: "parameter",
			schema: i
		}), i;
	}
	/**
	* Registers a new path that would be generated under paths:
	*/
	registerPath(e) {
		this._definitions.push({
			type: "route",
			route: e
		});
	}
	/**
	* Registers a new webhook that would be generated under webhooks:
	*/
	registerWebhook(e) {
		this._definitions.push({
			type: "webhook",
			webhook: e
		});
	}
	/**
	* Registers a raw OpenAPI component. Use this if you have a simple object instead of a Zod schema.
	*
	* @param type The component type, e.g. `schemas`, `responses`, `securitySchemes`, etc.
	* @param name The name of the object, it is the key under the component
	*             type in the resulting OpenAPI document
	* @param component The actual object to put there
	*/
	registerComponent(e, t, n) {
		return this._definitions.push({
			type: "component",
			componentType: e,
			name: t,
			component: n
		}), {
			name: t,
			ref: { $ref: `#/components/${e}/${t}` }
		};
	}
	schemaWithRefId(e, t) {
		return t.openapi(e);
	}
}, I = class {
	constructor(e) {
		this.message = e;
	}
}, L = class extends I {
	constructor(e, t) {
		super(e), this.data = t;
	}
}, R = class extends I {
	constructor(e) {
		super(`Missing parameter data, please specify \`${e.missingField}\` and other OpenAPI parameter props using the \`param\` field of \`schema.openapi\``), this.data = e;
	}
};
function z(e, t) {
	try {
		return e();
	} catch (e) {
		throw e instanceof R ? new R(Object.assign(Object.assign({}, e.data), t)) : e;
	}
}
var ea = class extends I {
	constructor(e) {
		super("Unknown zod object type, please specify `type` and other OpenAPI props using `schema.openapi`."), this.data = e;
	}
}, ta = class {
	transform(e, t, n) {
		let r = e.def.element, i = (e.def.checks?.find((e) => e._zod.def.check === "min_length"))?._zod.def.minimum, a = (e.def.checks?.find((e) => e._zod.def.check === "max_length"))?._zod.def.maximum;
		return Object.assign(Object.assign({}, t("array")), {
			items: D(r) ? n(r) : {},
			minItems: i,
			maxItems: a
		});
	}
}, na = class {
	transform(e) {
		return Object.assign(Object.assign({}, e("string")), { pattern: "^d+$" });
	}
}, ra = class {
	transform(e, t, n, r, i) {
		let a = [...e.def.options], o = a.map(r);
		if (t) return { oneOf: n(o, t) };
		let s = e._zod.def.discriminator;
		return s ? {
			oneOf: o,
			discriminator: this.mapDiscriminator(a, s, i)
		} : (console.error("No discriminator found for discriminated union", e), { oneOf: o });
	}
	mapDiscriminator(e, t, n) {
		if (e.some((e) => P.getRefId(e) === void 0)) return;
		let r = {};
		return e.forEach((e) => {
			let i = P.getRefId(e), a = e.def.shape?.[t];
			if (E(a, "ZodEnum")) {
				Object.values(a._zod.def.entries).filter(qi).forEach((e) => {
					r[e] = n(i);
				});
				return;
			}
			let o = a?.def.values[0];
			r[o] = n(i);
		}), {
			propertyName: t,
			mapping: r
		};
	}
};
/**
* Numeric enums have a reverse mapping https://www.typescriptlang.org/docs/handbook/enums.html#reverse-mappings
* whereas string ones don't.
*
* This function checks if an enum is fully numeric - i.e all values are numbers or not.
* And filters out only the actual enum values when a reverse mapping is apparent.
*/
function ia(e) {
	let t = Object.keys(e).filter((t) => typeof e[e[t]] != "number").map((t) => e[t]), n = t.filter((e) => typeof e == "number").length;
	return {
		values: t,
		type: n === 0 ? "string" : n === t.length ? "numeric" : "mixed"
	};
}
var aa = class {
	transform(e, t, n) {
		let { type: r, values: i } = ia(e._zod.def.entries);
		if (r === "mixed") throw new I("Enum has mixed string and number values, please specify the OpenAPI type manually");
		return Object.assign(Object.assign({}, n(r === "numeric" ? "integer" : "string")), { enum: t ? [...i, null] : i });
	}
}, oa = class {
	transform(e, t, n, r) {
		let i = { allOf: this.flattenIntersectionTypes(e).map(r) };
		return t ? { anyOf: n([i], t) } : i;
	}
	flattenIntersectionTypes(e) {
		if (!E(e, "ZodIntersection")) return [e];
		let t = D(e._zod.def.left) ? this.flattenIntersectionTypes(e._zod.def.left) : [], n = D(e._zod.def.right) ? this.flattenIntersectionTypes(e._zod.def.right) : [];
		return [...t, ...n];
	}
}, sa = class {
	constructor() {
		this.bigIntTransformer = new na();
	}
	transform(e, t) {
		let n = typeof e.def.values[0];
		return n === "boolean" || n === "number" || n === "string" || n === "object" ? Object.assign(Object.assign({}, t(n)), { enum: [e.def.values[0]] }) : n === "bigint" ? this.bigIntTransformer.transform(t) : t("null");
	}
}, ca = class {
	transform(e, t, n) {
		return Object.assign(Object.assign(Object.assign({}, t("number")), t(e.format === "safeint" ? "integer" : "number")), n(e.def.checks ?? []));
	}
}, la = class {
	transform(e, t, n, r) {
		let i = P.getInternalMetadata(e)?.extendedFrom, a = this.requiredKeysOf(e), o = j(e.def.shape, r);
		if (!i) return Object.assign(Object.assign(Object.assign(Object.assign({}, n("object")), {
			properties: o,
			default: t
		}), a.length > 0 ? { required: a } : {}), this.generateAdditionalProperties(e, r));
		let s = i.schema;
		r(s);
		let c = this.requiredKeysOf(s), l = j(s?.def.shape, r), u = Object.fromEntries(Object.entries(o).filter(([e, t]) => !N(l[e], t))), d = a.filter((e) => !c.includes(e)), f = Object.assign(Object.assign(Object.assign(Object.assign({}, n("object")), {
			default: t,
			properties: u
		}), d.length > 0 ? { required: d } : {}), this.generateAdditionalProperties(e, r));
		return { allOf: [{ $ref: `#/components/schemas/${i.refId}` }, f] };
	}
	generateAdditionalProperties(e, t) {
		let n = e.def.catchall;
		return n ? E(n, "ZodNever") ? { additionalProperties: !1 } : D(n) ? { additionalProperties: t(n) } : {} : {};
	}
	requiredKeysOf(e) {
		return Object.entries(e.def.shape).filter(([e, t]) => !Bi(t)).map(([e, t]) => e);
	}
}, ua = class {
	transform(e, t, n) {
		let r = e.valueType, i = e.keyType, a = D(r) ? n(r) : {};
		if (E(i, "ZodEnum")) {
			let e = Object.values(i._zod.def.entries).filter(qi).reduce((e, t) => Object.assign(Object.assign({}, e), { [t]: a }), {});
			return Object.assign(Object.assign({}, t("object")), { properties: e });
		}
		return Object.assign(Object.assign({}, t("object")), { additionalProperties: a });
	}
};
function da(e) {
	return e._zod.def.check === "length_equals";
}
function fa(e) {
	return e._zod.def.check === "string_format" && e._zod.def.format === "regex";
}
var pa = class {
	transform(e, t) {
		let n = (e.def.checks?.find(fa))?._zod.def.pattern.toString().replace(/^\/|\/$/g, ""), r = (e.def.checks?.find(da))?._zod.def.length, i = Number.isFinite(e.minLength) ? e.minLength ?? void 0 : void 0, a = Number.isFinite(e.maxLength) ? e.maxLength ?? void 0 : void 0;
		return Object.assign(Object.assign({}, t("string")), {
			minLength: r ?? i,
			maxLength: r ?? a,
			format: this.mapStringFormat(e),
			pattern: n
		});
	}
	/**
	* Attempts to map Zod strings to known formats
	* https://json-schema.org/understanding-json-schema/reference/string.html#built-in-formats
	*/
	mapStringFormat(e) {
		if (e.format === "uuid") return "uuid";
		if (e.format === "email") return "email";
		if (e.format === "url") return "uri";
		if (e.format === "date") return "date";
		if (e.format === "datetime") return "date-time";
		if (e.format === "cuid") return "cuid";
		if (e.format === "cuid2") return "cuid2";
		if (e.format === "ulid") return "ulid";
		if (e.format === "ipv4" || e.format === "ipv6") return "ip";
		if (e.format === "emoji") return "emoji";
	}
}, ma = class {
	constructor(e) {
		this.versionSpecifics = e;
	}
	transform(e, t, n) {
		let r = e._zod.def.items.map((e) => D(e) ? n(e) : {});
		return Object.assign(Object.assign({}, t("array")), this.versionSpecifics.mapTupleItems(r));
	}
}, ha = class {
	constructor(e) {
		this.options = e;
	}
	transform(e, t, n) {
		let r = P.getInternalMetadata(e)?.unionPreferredType ?? this.options?.unionPreferredType ?? "anyOf", i = this.flattenUnionTypes(e).map((e) => n(this.unwrapNullable(e)));
		return { [r]: t(i) };
	}
	flattenUnionTypes(e) {
		return E(e, "ZodUnion") ? e.def.options.flatMap((e) => D(e) ? this.flattenUnionTypes(e) : []) : [e];
	}
	unwrapNullable(e) {
		if (E(e, "ZodNullable")) {
			let t = e.unwrap();
			if (D(t)) return this.unwrapNullable(t);
		}
		return e;
	}
}, ga = class {
	transform(e) {
		return Object.assign(Object.assign({}, e("string")), { format: "date-time" });
	}
}, _a = class e {
	transform(t, n, r, i) {
		let a = n(t._zod.def.getter());
		return e.mapRecursive(a, r, i);
	}
	static mapRecursive(e, t, n) {
		return "$ref" in e ? n(e) : e.type ? Object.assign(Object.assign({}, e), t(e.type)) : e;
	}
}, va = class {
	transform(e, t) {
		let n = e.def.parts.map((e) => this.generatePattern(e)).join("");
		return Object.assign(Object.assign({}, t("string")), { pattern: `^${n}$` });
	}
	generatePattern(e) {
		if (typeof e == "string" || typeof e == "number" || typeof e == "boolean" || typeof e == "bigint" || e == null) return this.escapeRegex(String(e));
		if (E(e, "ZodLiteral")) {
			let t = e.def.values[0];
			return this.escapeRegex(String(t));
		}
		if (E(e, "ZodNumber")) return "[+-]?\\d+(\\.\\d+)?";
		if (E(e, "ZodBoolean")) return "(true|false)";
		if (E(e, "ZodEnum")) {
			let { values: t } = ia(e.def.entries);
			return `(${t.map((e) => this.escapeRegex(String(e))).join("|")})`;
		}
		return ".*";
	}
	escapeRegex(e) {
		return e.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
	}
}, ya = class {
	constructor(e, t) {
		this.versionSpecifics = e, this.objectTransformer = new la(), this.stringTransformer = new pa(), this.numberTransformer = new ca(), this.bigIntTransformer = new na(), this.dateTransformer = new ga(), this.lazyTransformer = new _a(), this.literalTransformer = new sa(), this.templateLiteralTransformer = new va(), this.enumTransformer = new aa(), this.arrayTransformer = new ta(), this.discriminatedUnionTransformer = new ra(), this.intersectionTransformer = new oa(), this.recordTransformer = new ua(), this.tupleTransformer = new ma(e), this.unionTransformer = new ha(t);
	}
	transform(e, t, n, r, i) {
		if (E(e, "ZodNull")) return this.versionSpecifics.nullType;
		if (E(e, "ZodUnknown") || E(e, "ZodAny")) return this.versionSpecifics.mapNullableType(void 0, t);
		if (E(e, "ZodObject")) return this.objectTransformer.transform(e, i, (e) => this.versionSpecifics.mapNullableType(e, t), n);
		let a = this.transformSchemaWithoutDefault(e, t, n, r);
		return Object.assign(Object.assign({}, a), { default: i });
	}
	transformSchemaWithoutDefault(e, t, n, r) {
		if (E(e, "ZodUnknown") || E(e, "ZodAny")) return this.versionSpecifics.mapNullableType(void 0, t);
		if (E(e, "ZodString")) return this.stringTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t));
		if (E(e, "ZodNumber")) return this.numberTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t), (e) => this.versionSpecifics.getNumberChecks(e));
		if (E(e, "ZodBigInt")) return this.bigIntTransformer.transform((e) => this.versionSpecifics.mapNullableType(e, t));
		if (E(e, "ZodBoolean")) return this.versionSpecifics.mapNullableType("boolean", t);
		if (E(e, "ZodLazy")) return this.lazyTransformer.transform(e, n, (e) => this.versionSpecifics.mapNullableType(e, t), (e) => this.versionSpecifics.mapNullableOfRef(e, t));
		if (E(e, "ZodLiteral")) return this.literalTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t));
		if (E(e, "ZodTemplateLiteral")) return this.templateLiteralTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t));
		if (E(e, "ZodEnum")) return this.enumTransformer.transform(e, t, (e) => this.versionSpecifics.mapNullableType(e, t));
		if (E(e, "ZodArray")) return this.arrayTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t), n);
		if (E(e, "ZodTuple")) return this.tupleTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t), n);
		if (E(e, "ZodDiscriminatedUnion")) return this.discriminatedUnionTransformer.transform(e, t, (e) => this.versionSpecifics.mapNullableOfArray(e, t), n, r);
		if (E(e, "ZodUnion")) return this.unionTransformer.transform(e, (e) => this.versionSpecifics.mapNullableOfArray(e, t), n);
		if (E(e, "ZodIntersection")) return this.intersectionTransformer.transform(e, t, (e) => this.versionSpecifics.mapNullableOfArray(e, t), n);
		if (E(e, "ZodRecord")) return this.recordTransformer.transform(e, (e) => this.versionSpecifics.mapNullableType(e, t), n);
		if (E(e, "ZodDate")) return this.dateTransformer.transform((e) => this.versionSpecifics.mapNullableType(e, t));
		let i = P.getRefId(e);
		throw new ea({
			currentSchema: e.def,
			schemaName: i
		});
	}
}, ba = class {
	constructor(e, t, n) {
		this.definitions = e, this.versionSpecifics = t, this.options = n, this.schemaRefs = {}, this.paramRefs = {}, this.pathRefs = {}, this.rawComponents = [], this.openApiTransformer = new ya(t, n), this.sortDefinitions();
	}
	generateDocumentData() {
		return this.definitions.forEach((e) => this.generateSingle(e)), {
			components: this.buildComponents(),
			paths: this.pathRefs
		};
	}
	generateComponents() {
		return this.definitions.forEach((e) => this.generateSingle(e)), { components: this.buildComponents() };
	}
	buildComponents() {
		let e = {};
		this.rawComponents.forEach(({ componentType: t, name: n, component: r }) => {
			e[t] ?? (e[t] = {}), e[t][n] = r;
		});
		let t = Object.assign(Object.assign({}, e.schemas ?? {}), this.filteredSchemaRefs), n = this.options?.sortComponents === "alphabetically" ? Ji(t) : t, r = Object.assign(Object.assign({}, e.parameters ?? {}), this.paramRefs), i = this.options?.sortComponents === "alphabetically" ? Ji(r) : r;
		return Object.assign(Object.assign({}, e), {
			schemas: n,
			parameters: i
		});
	}
	isNotPendingRefEntry(e) {
		return e[1] !== "pending";
	}
	get filteredSchemaRefs() {
		let e = Object.entries(this.schemaRefs).filter(this.isNotPendingRefEntry);
		return Object.fromEntries(e);
	}
	sortDefinitions() {
		let e = [
			"schema",
			"parameter",
			"component",
			"route"
		];
		this.definitions.sort((t, n) => "type" in t ? "type" in n ? e.findIndex((e) => e === t.type) - e.findIndex((e) => e === n.type) : 1 : "type" in n ? -1 : 0);
	}
	generateSingle(e) {
		if (!("type" in e)) {
			this.generateSchemaWithRef(e);
			return;
		}
		switch (e.type) {
			case "parameter":
				this.generateParameterDefinition(e.schema);
				return;
			case "schema":
				this.generateSchemaWithRef(e.schema);
				return;
			case "route":
				this.generateSingleRoute(e.route);
				return;
			case "component":
				this.rawComponents.push(e);
				return;
		}
	}
	generateParameterDefinition(e) {
		let t = P.getRefId(e), n = this.generateParameter(e);
		return t && (this.paramRefs[t] = n), n;
	}
	getParameterRef(e, t) {
		let n = P.getOpenApiMetadata(e), r = P.getInternalMetadata(e), i = n?.param, a = r?.refId ? this.paramRefs[r.refId] : void 0;
		if (!(!r?.refId || !a)) {
			if (i && a.in !== i.in || t?.in && a.in !== t.in) throw new L(`Conflicting location for parameter ${a.name}`, {
				key: "in",
				values: Gi([
					a.in,
					t?.in,
					i?.in
				])
			});
			if (i && a.name !== i.name || t?.name && a.name !== t?.name) throw new L("Conflicting names for parameter", {
				key: "name",
				values: Gi([
					a.name,
					t?.name,
					i?.name
				])
			});
			return { $ref: `#/components/parameters/${r.refId}` };
		}
	}
	generateInlineParameters(e, t) {
		let n = P.getOpenApiMetadata(e)?.param, r = this.getParameterRef(e, { in: t });
		if (r) return [r];
		if (E(e, "ZodObject")) {
			let n = e.def.shape;
			return Object.entries(n).map(([e, n]) => {
				let r = P.getOpenApiMetadata(n), i = this.getParameterRef(n, {
					in: t,
					name: e
				});
				if (i) return i;
				let a = r?.param;
				if (a?.name && a.name !== e) throw new L("Conflicting names for parameter", {
					key: "name",
					values: [e, a.name]
				});
				if (a?.in && a.in !== t) throw new L(`Conflicting location for parameter ${a.name ?? e}`, {
					key: "in",
					values: [t, a.in]
				});
				return this.generateParameter(n, {
					name: e,
					in: t
				});
			});
		}
		if (n?.in && n.in !== t) throw new L(`Conflicting location for parameter ${n.name}`, {
			key: "in",
			values: [t, n.in]
		});
		return [this.generateParameter(e, { in: t })];
	}
	generateSimpleParameter(e, t) {
		let n = P.getParamMetadata(e)?.param, r = Object.assign(Object.assign({}, n), t), i = !Bi(e) && !O(e), a = this.generateSchemaWithRef(e);
		return Object.assign({
			schema: a,
			required: i
		}, Object.keys(r).length > 0 ? P.buildParameterMetadata(r) : {});
	}
	generateParameter(e, t) {
		let n = P.getOpenApiMetadata(e)?.param, r = t?.name ?? n?.name, i = t?.in ?? n?.in;
		if (!r) throw new R({ missingField: "name" });
		if (!i) throw new R({
			missingField: "in",
			paramName: r
		});
		let a = this.generateSimpleParameter(e, t);
		return Object.assign(Object.assign({}, a), {
			in: i,
			name: r
		});
	}
	generateSchemaWithMetadata(e) {
		let t = P.unwrapChained(e), n = P.getOpenApiMetadata(e), r = P.getDefaultValue(e), i = P.getRefId(e);
		if (i && typeof this.schemaRefs[i] == "object") return this.schemaRefs[i];
		if (i && this.schemaRefs[i] === "pending") {
			let t = { $ref: this.generateSchemaRef(i) };
			return this.versionSpecifics.mapNullableOfRef(t, O(e));
		}
		i && !this.schemaRefs[i] && (this.schemaRefs[i] = "pending");
		let a = n?.type ? { type: n.type } : this.toOpenAPISchema(t, O(e), r);
		return n ? P.applySchemaMetadata(a, n) : M(a, A);
	}
	/**
	* Same as above but applies nullable
	*/
	constructReferencedOpenAPISchema(e) {
		let t = P.getOpenApiMetadata(e), n = P.unwrapChained(e), r = P.getDefaultValue(e), i = O(e);
		if (t?.type) return this.versionSpecifics.mapNullableType(t.type, i);
		let a = P.getRefId(e);
		if (a && typeof this.schemaRefs[a] == "object") return _a.mapRecursive(this.schemaRefs[a], (e) => this.versionSpecifics.mapNullableType(e, i), (e) => this.versionSpecifics.mapNullableOfRef(e, i));
		if (a && this.schemaRefs[a] === "pending") {
			let e = { $ref: this.generateSchemaRef(a) };
			return this.versionSpecifics.mapNullableOfRef(e, i);
		}
		return a && !this.schemaRefs[a] && (this.schemaRefs[a] = "pending"), this.toOpenAPISchema(n, i, r);
	}
	/**
	* Generates an OpenAPI SchemaObject or a ReferenceObject with all the provided metadata applied
	*/
	generateSimpleSchema(e) {
		let t = P.getOpenApiMetadata(e), n = P.getRefId(e);
		if (!n || !this.schemaRefs[n]) return this.generateSchemaWithMetadata(e);
		let r = this.schemaRefs[n], i = { $ref: this.generateSchemaRef(n) };
		if (this.schemaRefs[n] === "pending") return this.versionSpecifics.mapNullableOfRef(i, O(e));
		let a = M(P.buildSchemaMetadata(t ?? {}), (e, t) => e === void 0 || N(e, r[t]));
		if (a.type) return { allOf: [i, a] };
		let o = M(this.constructReferencedOpenAPISchema(e), (e, t) => e === void 0 || N(e, r[t])), s = P.applySchemaMetadata(o, a);
		return Object.keys(s).length > 0 ? { allOf: [i, s] } : i;
	}
	/**
	* Same as `generateSchema` but if the new schema is added into the
	* referenced schemas, it would return a ReferenceObject and not the
	* whole result.
	*
	* Should be used for nested objects, arrays, etc.
	*/
	generateSchemaWithRef(e) {
		let t = P.getRefId(e);
		return t && !this.schemaRefs[t] ? (this.schemaRefs[t] = this.generateSimpleSchema(e), { $ref: this.generateSchemaRef(t) }) : this.generateSimpleSchema(e);
	}
	generateSchemaRef(e) {
		return `#/components/schemas/${e}`;
	}
	getRequestBody(e) {
		if (!e) return;
		let { content: t } = e, n = T(e, ["content"]), r = this.getBodyContent(t);
		return Object.assign(Object.assign({}, n), { content: r });
	}
	getParameters(e) {
		if (!e) return [];
		let { headers: t } = e, n = this.cleanParameter(e.query), r = this.cleanParameter(e.params), i = this.cleanParameter(e.cookies), a = z(() => n ? this.generateInlineParameters(n, "query") : [], { location: "query" }), o = z(() => r ? this.generateInlineParameters(r, "path") : [], { location: "path" }), s = z(() => i ? this.generateInlineParameters(i, "cookie") : [], { location: "cookie" }), c = z(() => {
			if (Array.isArray(t)) return t.flatMap((e) => this.generateInlineParameters(e, "header"));
			let e = this.cleanParameter(t);
			return e ? this.generateInlineParameters(e, "header") : [];
		}, { location: "header" });
		return [
			...o,
			...a,
			...c,
			...s
		];
	}
	cleanParameter(e) {
		if (e) {
			if (E(e, "ZodPipe")) {
				let t = e._zod.def.in, n = e._zod.def.out;
				return E(t, "ZodObject") ? this.cleanParameter(t) : E(n, "ZodObject") ? this.cleanParameter(n) : void 0;
			}
			return e;
		}
	}
	generatePath(e) {
		let { method: t, path: n, request: r, responses: i } = e, a = T(e, [
			"method",
			"path",
			"request",
			"responses"
		]), o = j(i, (e) => this.getResponse(e)), s = z(() => this.getParameters(r), { route: `${t} ${n}` }), c = this.getRequestBody(r?.body);
		return { [t]: Object.assign(Object.assign(Object.assign(Object.assign({}, a), s.length > 0 ? { parameters: [...a.parameters || [], ...s] } : {}), c ? { requestBody: c } : {}), { responses: o }) };
	}
	generateSingleRoute(e) {
		let t = this.generatePath(e);
		return this.pathRefs[e.path] = Object.assign(Object.assign({}, this.pathRefs[e.path]), t), t;
	}
	getResponse(e) {
		if (this.isReferenceObject(e)) return e;
		let { content: t, headers: n } = e, r = T(e, ["content", "headers"]), i = t ? { content: this.getBodyContent(t) } : {};
		if (!n) return Object.assign(Object.assign({}, r), i);
		let a = E(n, "ZodObject") ? this.getResponseHeaders(n) : n;
		return Object.assign(Object.assign(Object.assign({}, r), { headers: a }), i);
	}
	isReferenceObject(e) {
		return "$ref" in e;
	}
	getResponseHeaders(e) {
		let t = e.def.shape;
		return j(t, (e) => this.generateSimpleParameter(e));
	}
	getBodyContent(e) {
		return j(e, (e) => {
			if (!e || !D(e.schema)) return e;
			let { schema: t } = e, n = T(e, ["schema"]), r = this.generateSchemaWithRef(t);
			return Object.assign({ schema: r }, n);
		});
	}
	toOpenAPISchema(e, t, n) {
		return this.openApiTransformer.transform(e, t, (e) => this.generateSchemaWithRef(e), (e) => this.generateSchemaRef(e), n);
	}
}, xa = class {
	get nullType() {
		return { nullable: !0 };
	}
	mapNullableOfArray(e, t) {
		return t && !e.some((e) => N(e, this.nullType)) ? [...e, this.nullType] : e;
	}
	mapNullableType(e, t) {
		return Object.assign(Object.assign({}, e ? { type: e } : void 0), t ? this.nullType : void 0);
	}
	mapNullableOfRef(e, t) {
		return t ? { allOf: [e, this.nullType] } : e;
	}
	mapTupleItems(e) {
		let t = Ki(e);
		return {
			items: t.length === 1 ? t[0] : { anyOf: t },
			minItems: e.length,
			maxItems: e.length
		};
	}
	getNumberChecks(e) {
		return Object.assign({}, ...e.map((e) => {
			switch (e._zod.def.check) {
				case "greater_than": {
					let t = e;
					return t._zod.def.inclusive ? { minimum: Number(t._zod.def.value) } : {
						minimum: Number(t._zod.def.value),
						exclusiveMinimum: !0
					};
				}
				case "less_than": {
					let t = e;
					return t._zod.def.inclusive ? { maximum: Number(t._zod.def.value) } : {
						maximum: Number(t._zod.def.value),
						exclusiveMaximum: !t._zod.def.inclusive
					};
				}
				default: return {};
			}
		}));
	}
}, Sa = class {
	constructor(e, t) {
		let n = new xa();
		this.generator = new ba(e, n, t);
	}
	generateDocument(e) {
		let t = this.generator.generateDocumentData();
		return Object.assign(Object.assign({}, e), t);
	}
	generateComponents() {
		return this.generator.generateComponents();
	}
}, Ca = class {
	get nullType() {
		return { type: "null" };
	}
	mapNullableOfArray(e, t) {
		return t && !e.some((e) => N(e, this.nullType)) ? [...e, this.nullType] : e;
	}
	mapNullableType(e, t) {
		return e ? t ? { type: Ki([...Array.isArray(e) ? e : [e], "null"]) } : { type: e } : {};
	}
	mapNullableOfRef(e, t) {
		return t ? { oneOf: [e, this.nullType] } : e;
	}
	mapTupleItems(e) {
		return { prefixItems: e };
	}
	getNumberChecks(e) {
		return Object.assign({}, ...e.map((e) => {
			switch (e._zod.def.check) {
				case "greater_than": {
					let t = e;
					return t._zod.def.inclusive ? { minimum: Number(t._zod.def.value) } : { exclusiveMinimum: Number(t._zod.def.value) };
				}
				case "less_than": {
					let t = e;
					return t._zod.def.inclusive ? { maximum: Number(t._zod.def.value) } : { exclusiveMaximum: Number(t._zod.def.value) };
				}
				default: return {};
			}
		}));
	}
};
function wa(e) {
	return "type" in e && e.type === "webhook";
}
var Ta = class {
	constructor(e, t) {
		this.definitions = e, this.webhookRefs = {};
		let n = new Ca();
		this.generator = new ba(this.definitions, n, t);
	}
	generateDocument(e) {
		let t = this.generator.generateDocumentData();
		return this.definitions.filter(wa).forEach((e) => this.generateSingleWebhook(e.webhook)), Object.assign(Object.assign(Object.assign({}, e), t), { webhooks: this.webhookRefs });
	}
	generateComponents() {
		return this.generator.generateComponents();
	}
	generateSingleWebhook(e) {
		let t = this.generator.generatePath(e);
		return this.webhookRefs[e.path] = Object.assign(Object.assign({}, this.webhookRefs[e.path]), t), t;
	}
}, Ea = {
	name: "HMAC",
	hash: "SHA-256"
}, Da = async (e) => {
	let t = typeof e == "string" ? new TextEncoder().encode(e) : e;
	return await crypto.subtle.importKey("raw", t, Ea, !1, ["sign", "verify"]);
}, Oa = async (e, t, n) => {
	try {
		let r = atob(e), i = new Uint8Array(r.length);
		for (let e = 0, t = r.length; e < t; e++) i[e] = r.charCodeAt(e);
		return await crypto.subtle.verify(Ea, n, i, new TextEncoder().encode(t));
	} catch {
		return !1;
	}
}, ka = /^[\w!#$%&'*.^`|~+-]+$/, Aa = /^[ !#-:<-[\]-~]*$/, ja = (e) => {
	let t = 0, n = e.length;
	for (; t < n;) {
		let n = e.charCodeAt(t);
		if (n !== 32 && n !== 9) break;
		t++;
	}
	for (; n > t;) {
		let t = e.charCodeAt(n - 1);
		if (t !== 32 && t !== 9) break;
		n--;
	}
	return t === 0 && n === e.length ? e : e.slice(t, n);
}, B = (e, t) => {
	if (t && e.indexOf(t) === -1) return {};
	let n = e.split(";"), r = Object.create(null);
	for (let e of n) {
		let n = e.indexOf("=");
		if (n === -1) continue;
		let i = ja(e.substring(0, n));
		if (t && t !== i || !ka.test(i) || i in r) continue;
		let a = ja(e.substring(n + 1));
		if (a.startsWith("\"") && a.endsWith("\"") && (a = a.slice(1, -1)), Aa.test(a) && (r[i] = a.indexOf("%") === -1 ? a : re(a, se), t)) break;
	}
	return r;
}, Ma = async (e, t, n) => {
	let r = Object.create(null), i = await Da(t);
	for (let [t, a] of Object.entries(B(e, n))) {
		let e = a.lastIndexOf(".");
		if (e < 1) continue;
		let n = a.substring(0, e), o = a.substring(e + 1);
		o.length !== 44 || !o.endsWith("=") || (r[t] = await Oa(o, n, i) ? n : !1);
	}
	return r;
}, V = (e, t, n) => {
	let r = e.req.raw.headers.get("Cookie");
	if (typeof t == "string") {
		if (!r) return;
		let e = t;
		return n === "secure" ? e = "__Secure-" + t : n === "host" && (e = "__Host-" + t), B(r, e)[e];
	}
	return r ? B(r) : {};
}, Na = async (e, t, n, r) => {
	let i = e.req.raw.headers.get("Cookie");
	if (typeof n == "string") {
		if (!i) return;
		let e = n;
		return r === "secure" ? e = "__Secure-" + n : r === "host" && (e = "__Host-" + n), (await Ma(i, t, e))[e];
	}
	return i ? await Ma(i, t) : {};
}, Pa = (e, t) => new Response(e, { headers: { "Content-Type": t } }).formData(), Fa = /^application\/([a-z-\.]+\+)?json(;\s*[a-zA-Z0-9\-]+\=([^;]+))*$/, Ia = /^multipart\/form-data(;\s?boundary=[a-zA-Z0-9'"()+_,\-./:=?]+)?$/, La = /^application\/x-www-form-urlencoded(;\s*[a-zA-Z0-9\-]+\=([^;]+))*$/, Ra = (e, t) => async (n, r) => {
	let i = {}, a = n.req.header("Content-Type");
	switch (e) {
		case "json":
			if (!a || !Fa.test(a)) break;
			try {
				i = await n.req.json();
			} catch {
				throw new h(400, { message: "Malformed JSON in request body" });
			}
			break;
		case "form": {
			if (!a || !(Ia.test(a) || La.test(a))) break;
			let e;
			if (n.req.bodyCache.formData) e = await n.req.bodyCache.formData;
			else try {
				e = await Pa(await n.req.arrayBuffer(), a), n.req.bodyCache.formData = e;
			} catch (e) {
				let t = "Malformed FormData request.";
				throw t += e instanceof Error ? ` ${e.message}` : ` ${String(e)}`, new h(400, { message: t });
			}
			let t = Object.create(null);
			e.forEach((e, n) => {
				n.endsWith("[]") ? (t[n] ??= []).push(e) : Array.isArray(t[n]) ? t[n].push(e) : Object.hasOwn(t, n) ? t[n] = [t[n], e] : t[n] = e;
			}), i = t;
			break;
		}
		case "query":
			i = Object.fromEntries(Object.entries(n.req.queries()).map(([e, t]) => t.length === 1 ? [e, t[0]] : [e, t]));
			break;
		case "param":
			i = n.req.param();
			break;
		case "header":
			i = n.req.header();
			break;
		case "cookie":
			i = V(n);
			break;
	}
	let o = await t(i, n);
	return o instanceof Response ? o : (n.req.addValidatedData(e, o), await r());
};
//#endregion
//#region node_modules/.pnpm/@hono+zod-validator@0.8.0_hono@4.12.27_zod@4.4.3/node_modules/@hono/zod-validator/dist/index.js
function za(e, t, n, r) {
	return Ra(e, async (i, a) => {
		let o = i;
		if (e === "header" && "_def" in t || e === "header" && "_zod" in t) {
			let e = Object.keys("in" in t ? t.in.shape : t.shape), n = Object.fromEntries(e.map((e) => [e.toLowerCase(), e]));
			o = Object.fromEntries(Object.entries(i).map(([e, t]) => [n[e] || e, t]));
		}
		let s = r && r.validationFunction ? await r.validationFunction(t, o) : await t.safeParseAsync(o);
		if (n) {
			let t = await n({
				data: o,
				...s,
				target: e
			}, a);
			if (t) {
				if (t instanceof Response) return t;
				if ("response" in t) return t.response;
			}
		}
		return s.success ? s.data : a.json(s, 400);
	});
}
var H = za, Ba = {
	invalid_type: "invalid_type",
	too_big: "too_big",
	too_small: "too_small",
	invalid_format: "invalid_format",
	not_multiple_of: "not_multiple_of",
	unrecognized_keys: "unrecognized_keys",
	invalid_union: "invalid_union",
	invalid_key: "invalid_key",
	invalid_element: "invalid_element",
	invalid_value: "invalid_value",
	custom: "custom"
};
/** @deprecated Use `z.config(params)` instead. */
function Va(e) {
	_({ customError: e });
}
/** @deprecated Use `z.config()` instead. */
function Ha() {
	return _().customError;
}
/** @deprecated Do not use. Stub definition, only included for zod-to-json-schema compatibility. */
var Ua;
Ua ||= {};
//#endregion
//#region node_modules/.pnpm/zod@4.4.3/node_modules/zod/v4/classic/from-json-schema.js
var U = {
	...Ne,
	...fi,
	iso: Se
}, Wa = new Set("$schema.$ref.$defs.definitions.$id.id.$comment.$anchor.$vocabulary.$dynamicRef.$dynamicAnchor.type.enum.const.anyOf.oneOf.allOf.not.properties.required.additionalProperties.patternProperties.propertyNames.minProperties.maxProperties.items.prefixItems.additionalItems.minItems.maxItems.uniqueItems.contains.minContains.maxContains.minLength.maxLength.pattern.format.minimum.maximum.exclusiveMinimum.exclusiveMaximum.multipleOf.description.default.contentEncoding.contentMediaType.contentSchema.unevaluatedItems.unevaluatedProperties.if.then.else.dependentSchemas.dependentRequired.nullable.readOnly".split("."));
function Ga(e, t) {
	let n = e.$schema;
	return n === "https://json-schema.org/draft/2020-12/schema" ? "draft-2020-12" : n === "http://json-schema.org/draft-07/schema#" ? "draft-7" : n === "http://json-schema.org/draft-04/schema#" ? "draft-4" : t ?? "draft-2020-12";
}
function Ka(e, t) {
	if (!e.startsWith("#")) throw Error("External $ref is not supported, only local refs (#/...) are allowed");
	let n = e.slice(1).split("/").filter(Boolean);
	if (n.length === 0) return t.rootSchema;
	let r = t.version === "draft-2020-12" ? "$defs" : "definitions";
	if (n[0] === r) {
		let r = n[1];
		if (!r || !t.defs[r]) throw Error(`Reference not found: ${e}`);
		return t.defs[r];
	}
	throw Error(`Reference not found: ${e}`);
}
function qa(e, t) {
	if (e.not !== void 0) {
		if (typeof e.not == "object" && Object.keys(e.not).length === 0) return U.never();
		throw Error("not is not supported in Zod (except { not: {} } for never)");
	}
	if (e.unevaluatedItems !== void 0) throw Error("unevaluatedItems is not supported");
	if (e.unevaluatedProperties !== void 0) throw Error("unevaluatedProperties is not supported");
	if (e.if !== void 0 || e.then !== void 0 || e.else !== void 0) throw Error("Conditional schemas (if/then/else) are not supported");
	if (e.dependentSchemas !== void 0 || e.dependentRequired !== void 0) throw Error("dependentSchemas and dependentRequired are not supported");
	if (e.$ref) {
		let n = e.$ref;
		if (t.refs.has(n)) return t.refs.get(n);
		if (t.processing.has(n)) return U.lazy(() => {
			if (!t.refs.has(n)) throw Error(`Circular reference not resolved: ${n}`);
			return t.refs.get(n);
		});
		t.processing.add(n);
		let r = W(Ka(n, t), t);
		return t.refs.set(n, r), t.processing.delete(n), r;
	}
	if (e.enum !== void 0) {
		let n = e.enum;
		if (t.version === "openapi-3.0" && e.nullable === !0 && n.length === 1 && n[0] === null) return U.null();
		if (n.length === 0) return U.never();
		if (n.length === 1) return U.literal(n[0]);
		if (n.every((e) => typeof e == "string")) return U.enum(n);
		let r = n.map((e) => U.literal(e));
		return r.length < 2 ? r[0] : U.union([
			r[0],
			r[1],
			...r.slice(2)
		]);
	}
	if (e.const !== void 0) return U.literal(e.const);
	let n = e.type;
	if (Array.isArray(n)) {
		let r = n.map((n) => qa({
			...e,
			type: n
		}, t));
		return r.length === 0 ? U.never() : r.length === 1 ? r[0] : U.union(r);
	}
	if (!n) return U.any();
	let r;
	switch (n) {
		case "string": {
			let t = U.string();
			if (e.format) {
				let n = e.format;
				n === "email" ? t = t.check(U.email()) : n === "uri" || n === "uri-reference" ? t = t.check(U.url()) : n === "uuid" || n === "guid" ? t = t.check(U.uuid()) : n === "date-time" ? t = t.check(U.iso.datetime()) : n === "date" ? t = t.check(U.iso.date()) : n === "time" ? t = t.check(U.iso.time()) : n === "duration" ? t = t.check(U.iso.duration()) : n === "ipv4" ? t = t.check(U.ipv4()) : n === "ipv6" ? t = t.check(U.ipv6()) : n === "mac" ? t = t.check(U.mac()) : n === "cidr" ? t = t.check(U.cidrv4()) : n === "cidr-v6" ? t = t.check(U.cidrv6()) : n === "base64" ? t = t.check(U.base64()) : n === "base64url" ? t = t.check(U.base64url()) : n === "e164" ? t = t.check(U.e164()) : n === "jwt" ? t = t.check(U.jwt()) : n === "emoji" ? t = t.check(U.emoji()) : n === "nanoid" ? t = t.check(U.nanoid()) : n === "cuid" ? t = t.check(U.cuid()) : n === "cuid2" ? t = t.check(U.cuid2()) : n === "ulid" ? t = t.check(U.ulid()) : n === "xid" ? t = t.check(U.xid()) : n === "ksuid" && (t = t.check(U.ksuid()));
			}
			typeof e.minLength == "number" && (t = t.min(e.minLength)), typeof e.maxLength == "number" && (t = t.max(e.maxLength)), e.pattern && (t = t.regex(new RegExp(e.pattern))), r = t;
			break;
		}
		case "number":
		case "integer": {
			let t = n === "integer" ? U.number().int() : U.number();
			typeof e.minimum == "number" && (t = t.min(e.minimum)), typeof e.maximum == "number" && (t = t.max(e.maximum)), typeof e.exclusiveMinimum == "number" ? t = t.gt(e.exclusiveMinimum) : e.exclusiveMinimum === !0 && typeof e.minimum == "number" && (t = t.gt(e.minimum)), typeof e.exclusiveMaximum == "number" ? t = t.lt(e.exclusiveMaximum) : e.exclusiveMaximum === !0 && typeof e.maximum == "number" && (t = t.lt(e.maximum)), typeof e.multipleOf == "number" && (t = t.multipleOf(e.multipleOf)), r = t;
			break;
		}
		case "boolean":
			r = U.boolean();
			break;
		case "null":
			r = U.null();
			break;
		case "object": {
			let n = {}, i = e.properties || {}, a = new Set(e.required || []);
			for (let [e, r] of Object.entries(i)) {
				let i = W(r, t);
				n[e] = a.has(e) ? i : i.optional();
			}
			if (e.propertyNames) {
				let i = W(e.propertyNames, t), a = e.additionalProperties && typeof e.additionalProperties == "object" ? W(e.additionalProperties, t) : U.any();
				if (Object.keys(n).length === 0) {
					r = U.record(i, a);
					break;
				}
				let o = U.object(n).passthrough(), s = U.looseRecord(i, a);
				r = U.intersection(o, s);
				break;
			}
			if (e.patternProperties) {
				let i = e.patternProperties, a = Object.keys(i), o = [];
				for (let e of a) {
					let n = W(i[e], t), r = U.string().regex(new RegExp(e));
					o.push(U.looseRecord(r, n));
				}
				let s = [];
				if (Object.keys(n).length > 0 && s.push(U.object(n).passthrough()), s.push(...o), s.length === 0) r = U.object({}).passthrough();
				else if (s.length === 1) r = s[0];
				else {
					let e = U.intersection(s[0], s[1]);
					for (let t = 2; t < s.length; t++) e = U.intersection(e, s[t]);
					r = e;
				}
				break;
			}
			let o = U.object(n);
			r = e.additionalProperties === !1 ? o.strict() : typeof e.additionalProperties == "object" ? o.catchall(W(e.additionalProperties, t)) : o.passthrough();
			break;
		}
		case "array": {
			let n = e.prefixItems, i = e.items;
			if (n && Array.isArray(n)) {
				let a = n.map((e) => W(e, t)), o = i && typeof i == "object" && !Array.isArray(i) ? W(i, t) : void 0;
				r = o ? U.tuple(a).rest(o) : U.tuple(a), typeof e.minItems == "number" && (r = r.check(U.minLength(e.minItems))), typeof e.maxItems == "number" && (r = r.check(U.maxLength(e.maxItems)));
			} else if (Array.isArray(i)) {
				let n = i.map((e) => W(e, t)), a = e.additionalItems && typeof e.additionalItems == "object" ? W(e.additionalItems, t) : void 0;
				r = a ? U.tuple(n).rest(a) : U.tuple(n), typeof e.minItems == "number" && (r = r.check(U.minLength(e.minItems))), typeof e.maxItems == "number" && (r = r.check(U.maxLength(e.maxItems)));
			} else if (i !== void 0) {
				let n = W(i, t), a = U.array(n);
				typeof e.minItems == "number" && (a = a.min(e.minItems)), typeof e.maxItems == "number" && (a = a.max(e.maxItems)), r = a;
			} else r = U.array(U.any());
			break;
		}
		default: throw Error(`Unsupported type: ${n}`);
	}
	return r;
}
function W(e, t) {
	if (typeof e == "boolean") return e ? U.any() : U.never();
	let n = qa(e, t), r = e.type || e.enum !== void 0 || e.const !== void 0;
	if (e.anyOf && Array.isArray(e.anyOf)) {
		let i = e.anyOf.map((e) => W(e, t)), a = U.union(i);
		n = r ? U.intersection(n, a) : a;
	}
	if (e.oneOf && Array.isArray(e.oneOf)) {
		let i = e.oneOf.map((e) => W(e, t)), a = U.xor(i);
		n = r ? U.intersection(n, a) : a;
	}
	if (e.allOf && Array.isArray(e.allOf)) if (e.allOf.length === 0) n = r ? n : U.any();
	else {
		let i = r ? n : W(e.allOf[0], t), a = +!r;
		for (let n = a; n < e.allOf.length; n++) i = U.intersection(i, W(e.allOf[n], t));
		n = i;
	}
	e.nullable === !0 && t.version === "openapi-3.0" && (n = U.nullable(n)), e.readOnly === !0 && (n = U.readonly(n)), e.default !== void 0 && (n = n.default(e.default));
	let i = {};
	for (let t of [
		"$id",
		"id",
		"$comment",
		"$anchor",
		"$vocabulary",
		"$dynamicRef",
		"$dynamicAnchor"
	]) t in e && (i[t] = e[t]);
	for (let t of [
		"contentEncoding",
		"contentMediaType",
		"contentSchema"
	]) t in e && (i[t] = e[t]);
	for (let t of Object.keys(e)) Wa.has(t) || (i[t] = e[t]);
	return Object.keys(i).length > 0 && t.registry.add(n, i), e.description && (n = n.describe(e.description)), n;
}
/**
* Converts a JSON Schema to a Zod schema. This function should be considered semi-experimental. It's behavior is liable to change. */
function Ja(e, t) {
	if (typeof e == "boolean") return e ? U.any() : U.never();
	let n;
	try {
		n = JSON.parse(JSON.stringify(e));
	} catch {
		throw Error("fromJSONSchema input is not valid JSON (possibly cyclic); use $defs/$ref for recursive schemas");
	}
	let r = {
		version: Ga(n, t?.defaultTarget),
		defs: n.$defs || n.definitions || {},
		refs: new Map(),
		processing: new Set(),
		rootSchema: n,
		registry: t?.registry ?? ni
	};
	return W(n, r);
}
//#endregion
//#region node_modules/.pnpm/zod@4.4.3/node_modules/zod/v4/classic/coerce.js
var Ya = e({
	bigint: () => $a,
	boolean: () => Qa,
	date: () => eo,
	number: () => Za,
	string: () => Xa
});
function Xa(e) {
	return ct(le, e);
}
function Za(e) {
	return ar(Be, e);
}
function Qa(e) {
	return lr(Gr, e);
}
function $a(e) {
	return gt(pn, e);
}
function eo(e) {
	return he(Hn, e);
}
//#endregion
//#region node_modules/.pnpm/zod@4.4.3/node_modules/zod/v4/classic/external.js
var to = e({
	$brand: () => hi,
	$input: () => wn,
	$output: () => fr,
	NEVER: () => At,
	TimePrecision: () => Ee,
	ZodAny: () => Xr,
	ZodArray: () => xr,
	ZodBase64: () => Br,
	ZodBase64URL: () => Qn,
	ZodBigInt: () => pn,
	ZodBigIntFormat: () => Er,
	ZodBoolean: () => Gr,
	ZodCIDRv4: () => Cn,
	ZodCIDRv6: () => dr,
	ZodCUID: () => ti,
	ZodCUID2: () => On,
	ZodCatch: () => Ln,
	ZodCodec: () => jr,
	ZodCustom: () => gr,
	ZodCustomStringFormat: () => qn,
	ZodDate: () => Hn,
	ZodDefault: () => cn,
	ZodDiscriminatedUnion: () => oi,
	ZodE164: () => yi,
	ZodEmail: () => vn,
	ZodEmoji: () => mi,
	ZodEnum: () => kt,
	ZodError: () => dn,
	ZodExactOptional: () => be,
	ZodFile: () => di,
	ZodFirstPartyTypeKind: () => Ua,
	ZodFunction: () => Pt,
	ZodGUID: () => Oe,
	ZodIPv4: () => we,
	ZodIPv6: () => mt,
	ZodISODate: () => Si,
	ZodISODateTime: () => xn,
	ZodISODuration: () => _i,
	ZodISOTime: () => Mt,
	ZodIntersection: () => sr,
	ZodIssueCode: () => Ba,
	ZodJWT: () => pe,
	ZodKSUID: () => rr,
	ZodLazy: () => ot,
	ZodLiteral: () => ut,
	ZodMAC: () => vt,
	ZodMap: () => Me,
	ZodNaN: () => We,
	ZodNanoID: () => nt,
	ZodNever: () => Et,
	ZodNonOptional: () => Ci,
	ZodNull: () => ge,
	ZodNullable: () => Vt,
	ZodNumber: () => Be,
	ZodNumberFormat: () => Lt,
	ZodObject: () => Gt,
	ZodOptional: () => Ie,
	ZodPipe: () => Qe,
	ZodPrefault: () => Ir,
	ZodPreprocess: () => Je,
	ZodPromise: () => $t,
	ZodReadonly: () => Yt,
	ZodRealError: () => li,
	ZodRecord: () => rn,
	ZodSet: () => St,
	ZodString: () => le,
	ZodStringFormat: () => In,
	ZodSuccess: () => ei,
	ZodSymbol: () => Tr,
	ZodTemplateLiteral: () => Wr,
	ZodTransform: () => nr,
	ZodTuple: () => _n,
	ZodType: () => Ar,
	ZodULID: () => Yr,
	ZodURL: () => Dn,
	ZodUUID: () => hr,
	ZodUndefined: () => ai,
	ZodUnion: () => Mn,
	ZodUnknown: () => Vn,
	ZodVoid: () => Fr,
	ZodXID: () => br,
	ZodXor: () => Zn,
	_ZodString: () => Kn,
	_default: () => ui,
	_function: () => Sn,
	any: () => It,
	array: () => je,
	base64: () => De,
	base64url: () => _t,
	bigint: () => ur,
	boolean: () => g,
	catch: () => fn,
	check: () => or,
	cidrv4: () => lt,
	cidrv6: () => pt,
	clone: () => bi,
	codec: () => xt,
	coerce: () => Ya,
	config: () => _,
	core: () => Ft,
	cuid: () => Fe,
	cuid2: () => qe,
	custom: () => at,
	date: () => Ot,
	decode: () => gn,
	decodeAsync: () => kr,
	describe: () => Ei,
	discriminatedUnion: () => ye,
	e164: () => Wt,
	email: () => Ue,
	emoji: () => Bt,
	encode: () => Jr,
	encodeAsync: () => En,
	endsWith: () => ft,
	enum: () => x,
	exactOptional: () => Jt,
	file: () => ze,
	flattenError: () => Jn,
	float32: () => tt,
	float64: () => zr,
	formatError: () => Un,
	fromJSONSchema: () => Ja,
	function: () => Sn,
	getErrorMap: () => Ha,
	globalRegistry: () => ni,
	gt: () => bt,
	gte: () => Pe,
	guid: () => Ze,
	hash: () => nn,
	hex: () => Qt,
	hostname: () => sn,
	httpUrl: () => Tt,
	includes: () => Ke,
	instanceof: () => vi,
	int: () => fe,
	int32: () => Pn,
	int64: () => Qr,
	intersection: () => Cr,
	invertCodec: () => Hr,
	ipv4: () => er,
	ipv6: () => hn,
	iso: () => Se,
	json: () => Or,
	jwt: () => qr,
	keyof: () => Tn,
	ksuid: () => pr,
	lazy: () => ri,
	length: () => it,
	literal: () => An,
	locales: () => Rn,
	looseObject: () => zn,
	looseRecord: () => Nr,
	lowercase: () => Dt,
	lt: () => Ti,
	lte: () => ve,
	mac: () => vr,
	map: () => Yn,
	maxLength: () => Ut,
	maxSize: () => He,
	meta: () => Wn,
	mime: () => zt,
	minLength: () => qt,
	minSize: () => Re,
	multipleOf: () => et,
	nan: () => un,
	nanoid: () => ci,
	nativeEnum: () => xi,
	negative: () => Rr,
	never: () => bn,
	nonnegative: () => Xe,
	nonoptional: () => gi,
	nonpositive: () => tn,
	normalize: () => Zt,
	null: () => Nt,
	nullable: () => jt,
	nullish: () => xe,
	number: () => b,
	object: () => y,
	optional: () => ke,
	overwrite: () => on,
	parse: () => mr,
	parseAsync: () => ii,
	partialRecord: () => Te,
	pipe: () => ht,
	positive: () => wt,
	prefault: () => cr,
	preprocess: () => me,
	prettifyError: () => ln,
	promise: () => ir,
	property: () => de,
	readonly: () => st,
	record: () => dt,
	refine: () => yt,
	regex: () => Nn,
	regexes: () => _r,
	registry: () => kn,
	safeDecode: () => jn,
	safeDecodeAsync: () => Bn,
	safeEncode: () => Pr,
	safeEncodeAsync: () => yr,
	safeParse: () => Xn,
	safeParseAsync: () => Gn,
	set: () => Ge,
	setErrorMap: () => Va,
	size: () => Zr,
	slugify: () => Sr,
	startsWith: () => Vr,
	strictObject: () => rt,
	string: () => v,
	stringFormat: () => wi,
	stringbool: () => _e,
	success: () => Ht,
	superRefine: () => Ve,
	symbol: () => Rt,
	templateLiteral: () => Kt,
	toJSONSchema: () => Ae,
	toLowerCase: () => $n,
	toUpperCase: () => mn,
	transform: () => Le,
	treeifyError: () => si,
	trim: () => Dr,
	tuple: () => $e,
	uint32: () => Lr,
	uint64: () => Ye,
	ulid: () => en,
	undefined: () => Ce,
	union: () => Xt,
	unknown: () => an,
	uppercase: () => Kr,
	url: () => Ct,
	util: () => yn,
	uuid: () => ue,
	uuidv4: () => Fn,
	uuidv6: () => $r,
	uuidv7: () => wr,
	void: () => pi,
	xid: () => Ur,
	xor: () => tr
});
_(Mr());
//#endregion
//#region node_modules/.pnpm/@hono+zod-openapi@1.4.0_hono@4.12.27_zod@4.4.3/node_modules/@hono/zod-openapi/dist/index.js
function no(e) {
	return typeof e == "object" && !!e;
}
function ro(e) {
	return !e || !no(e) ? !1 : typeof e.parse == "function" && typeof e.safeParse == "function" && typeof e.parseAsync == "function" && typeof e.safeParseAsync == "function";
}
var io = class e extends ie {
	openAPIRegistry;
	defaultHook;
	constructor(e) {
		super(e), this.openAPIRegistry = new $i(), this.defaultHook = e?.defaultHook;
	}
	/**
	*
	* @param {RouteConfig} route - The route definition which you create with `createRoute()`.
	* @param {Handler} handler - The handler. If you want to return a JSON object, you should specify the status code with `c.json()`.
	* @param {Hook} hook - Optional. The hook method defines what it should do after validation.
	* @example
	* app.openapi(
	*   route,
	*   (c) => {
	*     // ...
	*     return c.json(
	*       {
	*         age: 20,
	*         name: 'Young man',
	*       },
	*       200 // You should specify the status code even if it's 200.
	*     )
	*   },
	*  (result, c) => {
	*    if (!result.success) {
	*      return c.json(
	*        {
	*          code: 400,
	*          message: 'Custom Message',
	*        },
	*        400
	*      )
	*    }
	*  }
	*)
	*/
	openapi = ({ middleware: e, hide: t, ...n }, r, i = this.defaultHook) => {
		var a;
		t || this.openAPIRegistry.registerPath(n);
		let o = [];
		if (n.request?.query) {
			let e = H("query", n.request.query, i);
			o.push(e);
		}
		if (n.request?.params) {
			let e = H("param", n.request.params, i);
			o.push(e);
		}
		if (n.request?.headers) {
			let e = H("header", n.request.headers, i);
			o.push(e);
		}
		if (n.request?.cookies) {
			let e = H("cookie", n.request.cookies, i);
			o.push(e);
		}
		let s = (a = n.request) == null || (a = a.body) == null ? void 0 : a.content;
		if (s) for (let e of Object.keys(s)) {
			if (!s[e]) continue;
			let t = s[e].schema;
			if (ro(t)) {
				if (oo(e)) {
					var c;
					let e = H("json", t, i);
					!((c = n.request) == null || (c = c.body) == null) && c.required ? o.push(e) : o.push(async (t, n) => {
						if (t.req.header("content-type") && oo(t.req.header("content-type"))) return await e(t, n);
						t.req.addValidatedData("json", {}), await n();
					});
				}
				if (so(e)) {
					var l;
					let e = H("form", t, i);
					!((l = n.request) == null || (l = l.body) == null) && l.required ? o.push(e) : o.push(async (t, n) => {
						if (t.req.header("content-type") && so(t.req.header("content-type"))) return await e(t, n);
						t.req.addValidatedData("form", {}), await n();
					});
				}
			}
		}
		let u = e ? Array.isArray(e) ? e : [e] : [];
		return this.on([n.method], [n.path.replaceAll(/\/{(.+?)}/g, "/:$1")], ...u, ...o, r), this;
	};
	/**
	* Register a list of routes with full Type Safety and RPC support.
	* * @param inputs - An array of objects containing { route, handler, hook }.
	* Must be defined `as const` or inline to preserve tuple types.
	*/
	openapiRoutes = (e) => (e.filter(({ addRoute: e }) => e !== !1).forEach(({ route: e, handler: t, hook: n }) => {
		this.openapi(e, t, n);
	}), this);
	getOpenAPIDocument = (e, t) => {
		let n = new Sa(this.openAPIRegistry.definitions, t).generateDocument(e);
		return this._basePath ? ao(n, this._basePath) : n;
	};
	getOpenAPI31Document = (e, t) => {
		let n = new Ta(this.openAPIRegistry.definitions, t).generateDocument(e);
		return this._basePath ? ao(n, this._basePath) : n;
	};
	doc = (e, t, n) => this.get(e, (e) => {
		let r = typeof t == "function" ? t(e) : t, i = typeof n == "function" ? n(e) : n;
		try {
			let t = this.getOpenAPIDocument(r, i);
			return e.json(t);
		} catch (t) {
			return e.json(t, 500);
		}
	});
	doc31 = (e, t, n) => this.get(e, (e) => {
		let r = typeof t == "function" ? t(e) : t, i = typeof n == "function" ? n(e) : n;
		try {
			let t = this.getOpenAPI31Document(r, i);
			return e.json(t);
		} catch (t) {
			return e.json(t, 500);
		}
	});
	route(t, n) {
		let r = t.replaceAll(/:([^\/]+)/g, "{$1}");
		return super.route(t, n), n instanceof e && n.openAPIRegistry.definitions.forEach((e) => {
			switch (e.type) {
				case "component": return this.openAPIRegistry.registerComponent(e.componentType, e.name, e.component);
				case "route":
					this.openAPIRegistry.registerPath({
						...e.route,
						path: m(r, n._basePath.replaceAll(/:([^\/]+)/g, "{$1}"), e.route.path)
					});
					return;
				case "webhook":
					this.openAPIRegistry.registerWebhook({
						...e.webhook,
						path: m(r, n._basePath.replaceAll(/:([^\/]+)/g, "{$1}"), e.webhook.path)
					});
					return;
				case "schema": return this.openAPIRegistry.register(Qi(e.schema)._internal?.refId, e.schema);
				case "parameter": return this.openAPIRegistry.registerParameter(Qi(e.schema)._internal?.refId, e.schema);
				default: throw Error(`Unknown registry type: ${e}`);
			}
		}), this;
	}
	basePath(t) {
		return new e({
			...super.basePath(t),
			defaultHook: this.defaultHook
		});
	}
}, G = (e) => {
	let t = {
		...e,
		getRoutingPath() {
			return e.path.replaceAll(/\/{(.+?)}/g, "/:$1");
		}
	};
	return Object.defineProperty(t, "getRoutingPath", { enumerable: !1 });
};
Xi(to);
function ao(e, t) {
	let n = {};
	return Object.keys(e.paths).forEach((r) => {
		n[m(t.replaceAll(/:([^\/]+)/g, "{$1}"), r)] = e.paths[r];
	}), {
		...e,
		paths: n
	};
}
function oo(e) {
	return /^application\/([a-z-\.]+\+)?json/.test(e);
}
function so(e) {
	return e.startsWith("multipart/form-data") || e.startsWith("application/x-www-form-urlencoded");
}
//#endregion
//#region node_modules/.pnpm/hono@4.12.27/node_modules/hono/dist/utils/encode.js
var co = (e) => fo(e.replace(/_|-/g, (e) => ({
	_: "/",
	"-": "+"
})[e] ?? e)), lo = (e) => uo(e).replace(/\/|\+/g, (e) => ({
	"/": "_",
	"+": "-"
})[e] ?? e), uo = (e) => {
	let t = "", n = new Uint8Array(e);
	for (let e = 0, r = n.length; e < r; e++) t += String.fromCharCode(n[e]);
	return btoa(t);
}, fo = (e) => {
	let t = atob(e), n = new Uint8Array(new ArrayBuffer(t.length)), r = t.length / 2;
	for (let e = 0, i = t.length - 1; e <= r; e++, i--) n[e] = t.charCodeAt(e), n[i] = t.charCodeAt(i);
	return n;
}, K = ((e) => (e.HS256 = "HS256", e.HS384 = "HS384", e.HS512 = "HS512", e.RS256 = "RS256", e.RS384 = "RS384", e.RS512 = "RS512", e.PS256 = "PS256", e.PS384 = "PS384", e.PS512 = "PS512", e.ES256 = "ES256", e.ES384 = "ES384", e.ES512 = "ES512", e.EdDSA = "EdDSA", e))(K || {}), po = {
	deno: "Deno",
	bun: "Bun",
	workerd: "Cloudflare-Workers",
	node: "Node.js"
}, mo = () => {
	let e = globalThis;
	if (typeof navigator < "u" && typeof navigator.userAgent == "string") {
		for (let [e, t] of Object.entries(po)) if (ho(t)) return e;
	}
	return typeof e?.EdgeRuntime == "string" ? "edge-light" : e?.fastly === void 0 ? e?.process?.release?.name === "node" ? "node" : "other" : "fastly";
}, ho = (e) => navigator.userAgent.startsWith(e), go = class extends Error {
	constructor(e) {
		super(`${e} is not an implemented algorithm`), this.name = "JwtAlgorithmNotImplemented";
	}
}, _o = class extends Error {
	constructor() {
		super("JWT verification requires \"alg\" option to be specified"), this.name = "JwtAlgorithmRequired";
	}
}, vo = class extends Error {
	constructor(e, t) {
		super(`JWT algorithm mismatch: expected "${e}", got "${t}"`), this.name = "JwtAlgorithmMismatch";
	}
}, q = class extends Error {
	constructor(e) {
		super(`invalid JWT token: ${e}`), this.name = "JwtTokenInvalid";
	}
}, yo = class extends Error {
	constructor(e) {
		super(`token (${e}) is being used before it's valid`), this.name = "JwtTokenNotBefore";
	}
}, bo = class extends Error {
	constructor(e) {
		super(`token (${e}) expired`), this.name = "JwtTokenExpired";
	}
}, xo = class extends Error {
	constructor(e, t) {
		super(`Invalid "iat" claim, must be a valid number lower than "${e}" (iat: "${t}")`), this.name = "JwtTokenIssuedAt";
	}
}, So = class extends Error {
	constructor(e, t) {
		super(`expected issuer "${e}", got ${t ? `"${t}"` : "none"} `), this.name = "JwtTokenIssuer";
	}
}, Co = class extends Error {
	constructor(e) {
		super(`jwt header is invalid: ${JSON.stringify(e)}`), this.name = "JwtHeaderInvalid";
	}
}, wo = class extends Error {
	constructor(e) {
		super(`required "kid" in jwt header: ${JSON.stringify(e)}`), this.name = "JwtHeaderRequiresKid";
	}
}, To = class extends Error {
	constructor(e) {
		super(`symmetric algorithm "${e}" is not allowed for JWK verification`), this.name = "JwtSymmetricAlgorithmNotAllowed";
	}
}, Eo = class extends Error {
	constructor(e, t) {
		super(`algorithm "${e}" is not in the allowed list: [${t.join(", ")}]`), this.name = "JwtAlgorithmNotAllowed";
	}
}, Do = class extends Error {
	constructor(e) {
		super(`token(${e}) signature mismatched`), this.name = "JwtTokenSignatureMismatched";
	}
}, Oo = class extends Error {
	constructor(e) {
		super(`required "aud" in jwt payload: ${JSON.stringify(e)}`), this.name = "JwtPayloadRequiresAud";
	}
}, ko = class extends Error {
	constructor(e, t) {
		super(`expected audience "${Array.isArray(e) ? e.join(", ") : e}", got "${t}"`), this.name = "JwtTokenAudience";
	}
}, J = ((e) => (e.Encrypt = "encrypt", e.Decrypt = "decrypt", e.Sign = "sign", e.Verify = "verify", e.DeriveKey = "deriveKey", e.DeriveBits = "deriveBits", e.WrapKey = "wrapKey", e.UnwrapKey = "unwrapKey", e))(J || {}), Y = new TextEncoder(), Ao = new TextDecoder();
//#endregion
//#region node_modules/.pnpm/hono@4.12.27/node_modules/hono/dist/utils/jwt/jws.js
async function jo(e, t, n) {
	let r = Lo(t), i = await Po(e, r);
	return await crypto.subtle.sign(r, i, n);
}
async function Mo(e, t, n, r) {
	let i = Lo(t), a = await Fo(e, i);
	return await crypto.subtle.verify(i, a, n, r);
}
function No(e) {
	return fo(e.replace(/-+(BEGIN|END).*?-+/g, "").replace(/\s/g, ""));
}
async function Po(e, t) {
	if (!crypto.subtle || !crypto.subtle.importKey) throw Error("`crypto.subtle.importKey` is undefined. JWT auth middleware requires it.");
	if (Ro(e)) {
		if (e.type !== "private" && e.type !== "secret") throw Error(`unexpected key type: CryptoKey.type is ${e.type}, expected private or secret`);
		return e;
	}
	let n = [J.Sign];
	return typeof e == "object" ? await crypto.subtle.importKey("jwk", e, t, !1, n) : e.includes("PRIVATE") ? await crypto.subtle.importKey("pkcs8", No(e), t, !1, n) : await crypto.subtle.importKey("raw", Y.encode(e), t, !1, n);
}
async function Fo(e, t) {
	if (!crypto.subtle || !crypto.subtle.importKey) throw Error("`crypto.subtle.importKey` is undefined. JWT auth middleware requires it.");
	if (Ro(e)) {
		if (e.type === "public" || e.type === "secret") return e;
		e = await Io(e);
	}
	typeof e == "string" && e.includes("PRIVATE") && (e = await Io(await crypto.subtle.importKey("pkcs8", No(e), t, !0, [J.Sign])));
	let n = [J.Verify];
	return typeof e == "object" ? await crypto.subtle.importKey("jwk", e, t, !1, n) : e.includes("PUBLIC") ? await crypto.subtle.importKey("spki", No(e), t, !1, n) : await crypto.subtle.importKey("raw", Y.encode(e), t, !1, n);
}
async function Io(e) {
	if (e.type !== "private") throw Error(`unexpected key type: ${e.type}`);
	if (!e.extractable) throw Error("unexpected private key is unextractable");
	let t = await crypto.subtle.exportKey("jwk", e), { kty: n } = t, { alg: r, e: i, n: a } = t, { crv: o, x: s, y: c } = t;
	return {
		kty: n,
		alg: r,
		e: i,
		n: a,
		crv: o,
		x: s,
		y: c,
		key_ops: [J.Verify]
	};
}
function Lo(e) {
	switch (e) {
		case "HS256": return {
			name: "HMAC",
			hash: { name: "SHA-256" }
		};
		case "HS384": return {
			name: "HMAC",
			hash: { name: "SHA-384" }
		};
		case "HS512": return {
			name: "HMAC",
			hash: { name: "SHA-512" }
		};
		case "RS256": return {
			name: "RSASSA-PKCS1-v1_5",
			hash: { name: "SHA-256" }
		};
		case "RS384": return {
			name: "RSASSA-PKCS1-v1_5",
			hash: { name: "SHA-384" }
		};
		case "RS512": return {
			name: "RSASSA-PKCS1-v1_5",
			hash: { name: "SHA-512" }
		};
		case "PS256": return {
			name: "RSA-PSS",
			hash: { name: "SHA-256" },
			saltLength: 32
		};
		case "PS384": return {
			name: "RSA-PSS",
			hash: { name: "SHA-384" },
			saltLength: 48
		};
		case "PS512": return {
			name: "RSA-PSS",
			hash: { name: "SHA-512" },
			saltLength: 64
		};
		case "ES256": return {
			name: "ECDSA",
			hash: { name: "SHA-256" },
			namedCurve: "P-256"
		};
		case "ES384": return {
			name: "ECDSA",
			hash: { name: "SHA-384" },
			namedCurve: "P-384"
		};
		case "ES512": return {
			name: "ECDSA",
			hash: { name: "SHA-512" },
			namedCurve: "P-521"
		};
		case "EdDSA": return {
			name: "Ed25519",
			namedCurve: "Ed25519"
		};
		default: throw new go(e);
	}
}
function Ro(e) {
	return mo() === "node" && crypto.webcrypto ? e instanceof crypto.webcrypto.CryptoKey : e instanceof CryptoKey;
}
//#endregion
//#region node_modules/.pnpm/hono@4.12.27/node_modules/hono/dist/utils/jwt/jwt.js
var zo = (e) => lo(Y.encode(JSON.stringify(e)).buffer).replace(/=/g, ""), Bo = (e) => lo(e).replace(/=/g, ""), Vo = (e) => JSON.parse(Ao.decode(co(e)));
function Ho(e) {
	if (typeof e == "object" && e) {
		let t = e;
		return "alg" in t && Object.values(K).includes(t.alg) && (!("typ" in t) || t.typ === "JWT");
	}
	return !1;
}
var Uo = async (e, t, n = "HS256") => {
	let r = zo(e), i;
	typeof t == "object" && "alg" in t ? (n = t.alg, i = zo({
		alg: n,
		typ: "JWT",
		kid: t.kid
	})) : i = zo({
		alg: n,
		typ: "JWT"
	});
	let a = `${i}.${r}`;
	return `${a}.${Bo(await jo(t, n, Y.encode(a)))}`;
}, Wo = async (e, t, n) => {
	if (!n) throw new _o();
	let { alg: r, iss: i, nbf: a = !0, exp: o = !0, iat: s = !0, aud: c } = typeof n == "string" ? { alg: n } : n;
	if (!r) throw new _o();
	let l = e.split(".");
	if (l.length !== 3) throw new q(e);
	let { header: u, payload: d } = qo(e);
	if (!Ho(u)) throw new Co(u);
	if (u.alg !== r) throw new vo(r, u.alg);
	let f = Math.floor(Date.now() / 1e3);
	if (a && d.nbf !== void 0 && (typeof d.nbf != "number" || !Number.isFinite(d.nbf) || d.nbf > f)) throw new yo(e);
	if (o && d.exp !== void 0 && (typeof d.exp != "number" || !Number.isFinite(d.exp) || d.exp <= f)) throw new bo(e);
	if (s && d.iat !== void 0 && (typeof d.iat != "number" || !Number.isFinite(d.iat) || f < d.iat)) throw new xo(f, d.iat);
	if (i) {
		if (!d.iss) throw new So(i, null);
		if (typeof i == "string" && d.iss !== i || i instanceof RegExp && !i.test(d.iss)) throw new So(i, d.iss);
	}
	if (c) {
		if (!d.aud) throw new Oo(d);
		if (!(Array.isArray(d.aud) ? d.aud : [d.aud]).some((e) => c instanceof RegExp ? c.test(e) : typeof c == "string" ? e === c : Array.isArray(c) && c.includes(e))) throw new ko(c, d.aud);
	}
	let p = e.substring(0, e.lastIndexOf("."));
	if (!await Mo(t, r, co(l[2]), Y.encode(p))) throw new Do(e);
	return d;
}, Go = [
	K.HS256,
	K.HS384,
	K.HS512
], Ko = async (e, t, n) => {
	let r = t.verification || {}, i = Jo(e);
	if (!Ho(i)) throw new Co(i);
	if (!i.kid) throw new wo(i);
	if (Go.includes(i.alg)) throw new To(i.alg);
	if (!t.allowedAlgorithms.includes(i.alg)) throw new Eo(i.alg, t.allowedAlgorithms);
	let a = t.keys ? [...t.keys] : void 0;
	if (t.jwks_uri) {
		let e = await fetch(t.jwks_uri, n);
		if (!e.ok) throw Error(`failed to fetch JWKS from ${t.jwks_uri}`);
		let r = await e.json();
		if (!r.keys) throw Error("invalid JWKS response. \"keys\" field is missing");
		if (!Array.isArray(r.keys)) throw Error("invalid JWKS response. \"keys\" field is not an array");
		a ??= [], a.push(...r.keys);
	} else if (!a) throw Error("verifyWithJwks requires options for either \"keys\" or \"jwks_uri\" or both");
	let o = a.find((e) => e.kid === i.kid);
	if (!o) throw new q(e);
	if (o.alg && o.alg !== i.alg) throw new vo(o.alg, i.alg);
	return await Wo(e, o, {
		alg: i.alg,
		...r
	});
}, qo = (e) => {
	let t = e.split(".");
	if (t.length !== 3) throw new q(e);
	try {
		return {
			header: Vo(t[0]),
			payload: Vo(t[1])
		};
	} catch {
		throw new q(e);
	}
}, Jo = (e) => {
	let t = e.split(".");
	if (t.length !== 3) throw new q(e);
	try {
		return Vo(t[0]);
	} catch {
		throw new q(e);
	}
}, X = {
	sign: Uo,
	verify: Wo,
	decode: qo,
	verifyWithJwks: Ko
}, Yo = (e) => {
	let t = e.verification || {};
	if (!e || !e.secret) throw Error("JWT auth middleware requires options for \"secret\"");
	if (!e.alg) throw Error("JWT auth middleware requires options for \"alg\"");
	if (!crypto.subtle || !crypto.subtle.importKey) throw Error("`crypto.subtle.importKey` is undefined. JWT auth middleware requires it.");
	return async function(n, r) {
		let i = e.headerName || "Authorization", a = n.req.raw.headers.get(i), o;
		if (a) {
			let e = a.split(/\s+/);
			if (e.length !== 2 || e[0].toLowerCase() !== "bearer") {
				let e = "invalid credentials structure";
				throw new h(401, {
					message: e,
					res: Xo({
						ctx: n,
						error: "invalid_request",
						errDescription: e
					})
				});
			} else o = e[1];
		} else e.cookie && (o = typeof e.cookie == "string" ? V(n, e.cookie) : e.cookie.secret ? e.cookie.prefixOptions ? await Na(n, e.cookie.secret, e.cookie.key, e.cookie.prefixOptions) : await Na(n, e.cookie.secret, e.cookie.key) : e.cookie.prefixOptions ? V(n, e.cookie.key, e.cookie.prefixOptions) : V(n, e.cookie.key));
		if (!o) {
			let e = "no authorization included in request";
			throw new h(401, {
				message: e,
				res: Xo({
					ctx: n,
					error: "invalid_request",
					errDescription: e
				})
			});
		}
		let s, c;
		try {
			s = await X.verify(o, e.secret, {
				alg: e.alg,
				...t
			});
		} catch (e) {
			c = e;
		}
		if (!s) throw new h(401, {
			message: "Unauthorized",
			res: Xo({
				ctx: n,
				error: "invalid_token",
				statusText: "Unauthorized",
				errDescription: "token verification failure"
			}),
			cause: c
		});
		n.set("jwtPayload", s), await r();
	};
};
function Xo(e) {
	return new Response("Unauthorized", {
		status: 401,
		statusText: e.statusText,
		headers: { "WWW-Authenticate": `Bearer realm="${e.ctx.req.url}",error="${e.error}",error_description="${e.errDescription}"` }
	});
}
X.verifyWithJwks;
var Zo = X.verify;
X.decode;
var Qo = X.sign, $o = y({
	id: v(),
	iat: b()
}), es = y({
	title: v(),
	artist: v(),
	views: b(),
	uploadDate: v().optional(),
	imageSrc: v().nullable().optional(),
	isPaused: g().optional(),
	songDuration: b(),
	elapsedSeconds: b().optional(),
	url: v().optional(),
	album: v().nullable().optional(),
	videoId: v(),
	playlistId: v().optional(),
	mediaType: x([
		d.Audio,
		d.OriginalMusicVideo,
		d.UserGeneratedContent,
		d.PodcastEpisode,
		d.OtherVideo
	])
}), ts = y({ seconds: b() }), ns = y({ seconds: b() }), rs = y({ seconds: b() }), is = y({ iteration: b() }), as = y({ volume: b() }), os = y({ state: g() }), ss = y({ index: Za().int().nonnegative() }), cs = y({
	videoId: v(),
	insertPosition: x(["INSERT_AT_END", "INSERT_AFTER_CURRENT_VIDEO"]).optional().default("INSERT_AT_END")
}), ls = y({ toIndex: b() }), us = y({ index: b().int().nonnegative() }), ds = y({
	query: v(),
	params: v().optional(),
	continuation: v().optional()
}), Z = {
	previous: G({
		method: "post",
		path: "/api/v1/previous",
		summary: "play previous song",
		description: "Plays the previous song in the queue",
		responses: { 204: { description: "Success" } }
	}),
	next: G({
		method: "post",
		path: "/api/v1/next",
		summary: "play next song",
		description: "Plays the next song in the queue",
		responses: { 204: { description: "Success" } }
	}),
	play: G({
		method: "post",
		path: "/api/v1/play",
		summary: "Play",
		description: "Change the state of the player to play",
		responses: { 204: { description: "Success" } }
	}),
	pause: G({
		method: "post",
		path: "/api/v1/pause",
		summary: "Pause",
		description: "Change the state of the player to pause",
		responses: { 204: { description: "Success" } }
	}),
	togglePlay: G({
		method: "post",
		path: "/api/v1/toggle-play",
		summary: "Toggle play/pause",
		description: "Change the state of the player to play if paused, or pause if playing",
		responses: { 204: { description: "Success" } }
	}),
	getLikeState: G({
		method: "get",
		path: "/api/v1/like-state",
		summary: "get like state",
		description: "Get the current like state",
		responses: { 200: {
			description: "Success",
			content: { "application/json": { schema: y({ state: x(s).nullable() }) } }
		} }
	}),
	like: G({
		method: "post",
		path: "/api/v1/like",
		summary: "like song",
		description: "Set the current song as liked",
		responses: { 204: { description: "Success" } }
	}),
	dislike: G({
		method: "post",
		path: "/api/v1/dislike",
		summary: "dislike song",
		description: "Set the current song as disliked",
		responses: { 204: { description: "Success" } }
	}),
	seekTo: G({
		method: "post",
		path: "/api/v1/seek-to",
		summary: "seek",
		description: "Seek to a specific time in the current song",
		request: { body: {
			description: "seconds to seek to",
			content: { "application/json": { schema: ts } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	goBack: G({
		method: "post",
		path: "/api/v1/go-back",
		summary: "go back",
		description: "Move the current song back by a number of seconds",
		request: { body: {
			description: "seconds to go back",
			content: { "application/json": { schema: ns } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	goForward: G({
		method: "post",
		path: "/api/v1/go-forward",
		summary: "go forward",
		description: "Move the current song forward by a number of seconds",
		request: { body: {
			description: "seconds to go forward",
			content: { "application/json": { schema: rs } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	getShuffleState: G({
		method: "get",
		path: "/api/v1/shuffle",
		summary: "get shuffle state",
		description: "Get the current shuffle state",
		responses: { 200: {
			description: "Success",
			content: { "application/json": { schema: y({ state: g().nullable() }) } }
		} }
	}),
	shuffle: G({
		method: "post",
		path: "/api/v1/shuffle",
		summary: "shuffle",
		description: "Shuffle the queue",
		responses: { 204: { description: "Success" } }
	}),
	repeatMode: G({
		method: "get",
		path: "/api/v1/repeat-mode",
		summary: "get current repeat mode",
		description: "Get the current repeat mode (NONE, ALL, ONE)",
		responses: { 200: {
			description: "Success",
			content: { "application/json": { schema: y({ mode: x([
				"ONE",
				"NONE",
				"ALL"
			]).nullable() }) } }
		} }
	}),
	switchRepeat: G({
		method: "post",
		path: "/api/v1/switch-repeat",
		summary: "switch repeat",
		description: "Switch the repeat mode",
		request: { body: {
			description: "number of times to click the repeat button",
			content: { "application/json": { schema: is } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	setVolume: G({
		method: "post",
		path: "/api/v1/volume",
		summary: "set volume",
		description: "Set the volume of the player",
		request: { body: {
			description: "volume to set",
			content: { "application/json": { schema: as } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	getVolumeState: G({
		method: "get",
		path: "/api/v1/volume",
		summary: "get volume state",
		description: "Get the current volume state of the player",
		responses: { 200: {
			description: "Success",
			content: { "application/json": { schema: y({
				state: b(),
				isMuted: g()
			}) } }
		} }
	}),
	setFullscreen: G({
		method: "post",
		path: "/api/v1/fullscreen",
		summary: "set fullscreen",
		description: "Set the fullscreen state of the player",
		request: { body: {
			description: "fullscreen state",
			content: { "application/json": { schema: os } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	toggleMute: G({
		method: "post",
		path: "/api/v1/toggle-mute",
		summary: "toggle mute",
		description: "Toggle the mute state of the player",
		responses: { 204: { description: "Success" } }
	}),
	getFullscreenState: G({
		method: "get",
		path: "/api/v1/fullscreen",
		summary: "get fullscreen state",
		description: "Get the current fullscreen state",
		responses: { 200: {
			description: "Success",
			content: { "application/json": { schema: y({ state: g() }) } }
		} }
	}),
	oldQueueInfo: G({
		deprecated: !0,
		method: "get",
		path: "/api/v1/queue-info",
		summary: "get current queue info",
		description: "Get the current queue info",
		responses: {
			200: {
				description: "Success",
				content: { "application/json": { schema: y({}) } }
			},
			204: { description: "No queue info" }
		}
	}),
	oldSongInfo: G({
		deprecated: !0,
		method: "get",
		path: "/api/v1/song-info",
		summary: "get current song info",
		description: "Get the current song info",
		responses: {
			200: {
				description: "Success",
				content: { "application/json": { schema: es } }
			},
			204: { description: "No song info" }
		}
	}),
	songInfo: G({
		method: "get",
		path: "/api/v1/song",
		summary: "get current song info",
		description: "Get the current song info",
		responses: {
			200: {
				description: "Success",
				content: { "application/json": { schema: es } }
			},
			204: { description: "No song info" }
		}
	}),
	nextSongInfo: G({
		method: "get",
		path: "/api/v1/queue/next",
		summary: "get next song info",
		description: "Get information about the next song in the queue (relative index +1)",
		responses: {
			200: {
				description: "Success",
				content: { "application/json": { schema: es } }
			},
			204: { description: "No next song in queue" }
		}
	}),
	queueInfo: G({
		method: "get",
		path: "/api/v1/queue",
		summary: "get current queue info",
		description: "Get the current queue info",
		responses: {
			200: {
				description: "Success",
				content: { "application/json": { schema: y({}) } }
			},
			204: { description: "No queue info" }
		}
	}),
	addSongToQueue: G({
		method: "post",
		path: "/api/v1/queue",
		summary: "add song to queue",
		description: "Add a song to the queue",
		request: { body: {
			description: "video id of the song to add",
			content: { "application/json": { schema: cs } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	moveSongInQueue: G({
		method: "patch",
		path: "/api/v1/queue/{index}",
		summary: "move song in queue",
		description: "Move a song in the queue",
		request: {
			params: ss,
			body: {
				description: "index to move the song to",
				content: { "application/json": { schema: ls } }
			}
		},
		responses: { 204: { description: "Success" } }
	}),
	removeSongFromQueue: G({
		method: "delete",
		path: "/api/v1/queue/{index}",
		summary: "remove song from queue",
		description: "Remove a song from the queue",
		request: { params: ss },
		responses: { 204: { description: "Success" } }
	}),
	setQueueIndex: G({
		method: "patch",
		path: "/api/v1/queue",
		summary: "set queue index",
		description: "Set the current index of the queue",
		request: { body: {
			description: "index to move the song to",
			content: { "application/json": { schema: us } }
		} },
		responses: { 204: { description: "Success" } }
	}),
	clearQueue: G({
		method: "delete",
		path: "/api/v1/queue",
		summary: "clear queue",
		description: "Clear the queue",
		responses: { 204: { description: "Success" } }
	}),
	search: G({
		method: "post",
		path: "/api/v1/search",
		summary: "search for a song",
		description: "search for a song",
		request: { body: {
			description: "search query",
			content: { "application/json": { schema: ds } }
		} },
		responses: { 200: {
			description: "Success",
			content: { "application/json": { schema: y({}) } }
		} }
	})
}, fs = (e, { window: t }, n, r, i, a) => {
	let o = c(t);
	e.openapi(Z.previous, (e) => (o.previous(), e.status(204), e.body(null))), e.openapi(Z.next, (e) => (o.next(), e.status(204), e.body(null))), e.openapi(Z.play, (e) => (o.play(), e.status(204), e.body(null))), e.openapi(Z.pause, (e) => (o.pause(), e.status(204), e.body(null))), e.openapi(Z.togglePlay, (e) => (o.playPause(), e.status(204), e.body(null))), e.openapi(Z.getLikeState, async (e) => (e.status(200), e.json({ state: await i() ?? null }))), e.openapi(Z.like, (e) => (o.like(), e.status(204), e.body(null))), e.openapi(Z.dislike, (e) => (o.dislike(), e.status(204), e.body(null))), e.openapi(Z.seekTo, (e) => {
		let { seconds: t } = e.req.valid("json");
		return o.seekTo(t), e.status(204), e.body(null);
	}), e.openapi(Z.goBack, (e) => {
		let { seconds: t } = e.req.valid("json");
		return o.goBack(t), e.status(204), e.body(null);
	}), e.openapi(Z.goForward, (e) => {
		let { seconds: t } = e.req.valid("json");
		return o.goForward(t), e.status(204), e.body(null);
	}), e.openapi(Z.getShuffleState, async (e) => {
		let t = await new Promise((e) => {
			C.once("peard:get-shuffle-response", (t, n) => e(!!n)), o.requestShuffleInformation();
		});
		return e.status(200), e.json({ state: t });
	}), e.openapi(Z.shuffle, (e) => (o.shuffle(), e.status(204), e.body(null))), e.openapi(Z.repeatMode, async (e) => (e.status(200), e.json({ mode: await r() ?? null }))), e.openapi(Z.switchRepeat, (e) => {
		let { iteration: t } = e.req.valid("json");
		return o.switchRepeat(t), e.status(204), e.body(null);
	}), e.openapi(Z.setVolume, (e) => {
		let { volume: t } = e.req.valid("json");
		return o.setVolume(t), e.status(204), e.body(null);
	}), e.openapi(Z.getVolumeState, async (e) => (e.status(200), e.json(await a() ?? {
		state: 0,
		isMuted: !1
	}))), e.openapi(Z.setFullscreen, (e) => {
		let { state: t } = e.req.valid("json");
		return o.setFullscreen(t), e.status(204), e.body(null);
	}), e.openapi(Z.toggleMute, (e) => (o.muteUnmute(), e.status(204), e.body(null))), e.openapi(Z.getFullscreenState, async (e) => {
		let t = await new Promise((e) => {
			C.once("peard:set-fullscreen", (t, n) => e(!!n)), o.requestFullscreenInformation();
		});
		return e.status(200), e.json({ state: t });
	});
	let s = async (e) => {
		let t = await n();
		if (!t) return e.status(204), e.body(null);
		let r = { ...t };
		return delete r.image, e.status(200), e.json(r);
	};
	e.openapi(Z.oldSongInfo, s), e.openapi(Z.songInfo, s);
	let l = async (e) => {
		let t = await new Promise((e) => {
			C.once("peard:get-queue-response", (t, n) => e(n)), o.requestQueueInformation();
		});
		return t ? (e.status(200), e.json(t)) : (e.status(204), e.body(null));
	};
	e.openapi(Z.oldQueueInfo, l), e.openapi(Z.queueInfo, l), e.openapi(Z.nextSongInfo, async (e) => {
		let t = await new Promise((e) => {
			C.once("peard:get-queue-response", (t, n) => e(n)), o.requestQueueInformation();
		});
		if (!t?.items || t.items.length === 0) return e.status(204), e.body(null);
		let n = t.items.findIndex((e) => (e.playlistPanelVideoRenderer || e.playlistPanelVideoWrapperRenderer?.primaryRenderer?.playlistPanelVideoRenderer)?.selected === !0) + 1;
		if (n >= t.items.length) return e.status(204), e.body(null);
		let r = t.items[n], i = r.playlistPanelVideoRenderer || r.playlistPanelVideoWrapperRenderer?.primaryRenderer?.playlistPanelVideoRenderer;
		if (!i) return e.status(204), e.body(null);
		let a = {
			title: i.title?.runs?.[0]?.text,
			videoId: i.videoId,
			thumbnail: i.thumbnail,
			lengthText: i.lengthText,
			shortBylineText: i.shortBylineText
		};
		return e.status(200), e.json(a);
	}), e.openapi(Z.addSongToQueue, (e) => {
		let { videoId: t, insertPosition: n } = e.req.valid("json");
		return o.addSongToQueue(t, n), e.status(204), e.body(null);
	}), e.openapi(Z.moveSongInQueue, (e) => {
		let t = Number(e.req.param("index")), { toIndex: n } = e.req.valid("json");
		return o.moveSongInQueue(t, n), e.status(204), e.body(null);
	}), e.openapi(Z.removeSongFromQueue, (e) => {
		let t = Number(e.req.param("index"));
		return o.removeSongFromQueue(t), e.status(204), e.body(null);
	}), e.openapi(Z.setQueueIndex, (e) => {
		let { index: t } = e.req.valid("json");
		return o.setQueueIndex(t), e.status(204), e.body(null);
	}), e.openapi(Z.clearQueue, (e) => (o.clearQueue(), e.status(204), e.body(null))), e.openapi(Z.search, async (e) => {
		let { query: t, params: n, continuation: r } = e.req.valid("json"), i = await o.search(t, n, r);
		return e.status(200), e.json(i);
	});
}, ps = (e) => {
	let t = e.env.server ? e.env.server : e.env, n = t.incoming.socket.remoteAddress, r = t.incoming.socket.remotePort, i = t.incoming.socket.remoteFamily;
	return { remote: {
		address: n,
		port: r,
		addressType: i === "IPv4" ? "IPv4" : i === "IPv6" ? "IPv6" : void 0
	} };
}, Q = function(e) {
	return e.AUTH_AT_FIRST = "AUTH_AT_FIRST", e.NONE = "NONE", e;
}({}), $ = {
	enabled: !1,
	hostname: "0.0.0.0",
	port: 26538,
	authStrategy: "AUTH_AT_FIRST",
	secret: Date.now().toString(36),
	authorizedClients: [],
	useHttps: !1,
	certPath: "",
	keyPath: ""
}, ms = { request: G({
	method: "post",
	path: "/auth/{id}",
	summary: "",
	description: "",
	security: [],
	request: { params: y({ id: v() }) },
	responses: {
		200: {
			description: "Success",
			content: { "application/json": { schema: y({ accessToken: v() }) } }
		},
		403: { description: "Forbidden" }
	}
}) }, hs = (e, { getConfig: n, setConfig: r }) => {
	e.openapi(ms.request, async (e) => {
		let i = await n(), { id: a } = e.req.param();
		if (!i.authorizedClients.includes(a)) if (i.authStrategy === Q.AUTH_AT_FIRST) {
			if ((await S.showMessageBox({
				title: t("plugins.api-server.dialog.request.title"),
				message: t("plugins.api-server.dialog.request.message", {
					origin: ps(e).remote.address,
					ID: a
				}),
				buttons: [t("plugins.api-server.dialog.request.buttons.allow"), t("plugins.api-server.dialog.request.buttons.deny")],
				defaultId: 1,
				cancelId: 1
			})).response === 1) return e.status(403), e.body(null);
		} else i.authStrategy, Q.NONE;
		i.authorizedClients.includes(a) || r({ authorizedClients: [...i.authorizedClients, a] });
		let o = await Qo({
			id: a,
			iat: ~~(Date.now() / 1e3)
		}, i.secret);
		return e.status(200), e.json({ accessToken: o });
	});
}, gs = (e, { getConfig: t, ipc: n }, r) => {
	let i, o = "NONE", s = !1, c, d = new Set(), f = (e, t) => {
		d.forEach((n) => n.send(JSON.stringify({
			type: e,
			...t
		})));
	}, p = ({ songInfo: e, volumeState: t, repeat: n, shuffle: r }) => ({
		song: e,
		isPlaying: e ? !e.isPaused : !1,
		muted: t?.isMuted ?? !1,
		position: e?.elapsedSeconds ?? 0,
		volume: t?.state ?? 100,
		repeat: n,
		shuffle: r
	});
	Oi.once("before-quit", () => {
		f("PLAYER_STATE_CHANGED", {
			isPlaying: !1,
			position: c?.elapsedSeconds ?? 0
		});
	}), l((e, t) => {
		t === u.VideoSrcChanged && f("VIDEO_CHANGED", {
			song: e,
			position: 0
		}), t === u.PlayOrPaused && f("PLAYER_STATE_CHANGED", {
			isPlaying: !(e?.isPaused ?? !0),
			position: e.elapsedSeconds
		}), t === u.TimeChanged && f("POSITION_CHANGED", { position: e.elapsedSeconds }), c = { ...e };
	}), n.on("peard:volume-changed", (e) => {
		i = e, f("VOLUME_CHANGED", {
			volume: i.state,
			muted: i.isMuted
		});
	}), n.on("peard:repeat-changed", (e) => {
		o = e, f("REPEAT_CHANGED", { repeat: o });
	}), n.on("peard:seeked", (e) => {
		f("POSITION_CHANGED", { position: e });
	}), n.on("peard:shuffle-changed", (e) => {
		s = e, f("SHUFFLE_CHANGED", { shuffle: s });
	}), e.openapi(G({
		method: "get",
		path: "/api/v1/ws",
		summary: "websocket endpoint",
		description: "WebSocket endpoint for real-time updates",
		request: { query: y({ token: v().openapi({ description: "Authentication token. Required when the API server authStrategy is not NONE; optional otherwise." }).optional() }) },
		responses: { 101: { description: "Switching Protocols" } }
	}), r((e) => ({
		async onOpen(n, r) {
			let l = await t();
			if (l.authStrategy !== Q.NONE) {
				let t = e.req.query("token");
				if (!t) {
					r.close(1008, "Unauthorized");
					return;
				}
				try {
					let e = await Zo(t, l.secret, "HS256"), n = await $o.safeParseAsync(e);
					if (!n.success || !l.authorizedClients.includes(n.data.id)) {
						r.close(1008, "Unauthorized");
						return;
					}
				} catch (e) {
					console.error(a, "WebSocket authentication failed:", e), r.close(1008, "Unauthorized");
					return;
				}
			}
			d.add(r), r.send(JSON.stringify({
				type: "PLAYER_INFO",
				...p({
					songInfo: c,
					volumeState: i,
					repeat: o,
					shuffle: s
				})
			}));
		},
		onClose(e, t) {
			d.delete(t);
		}
	})));
}, _s = n({
	async start(e) {
		let t = await e.getConfig();
		this.init(e), l((e) => {
			this.songInfo = e;
		}), e.ipc.on("peard:player-api-loaded", () => {
			e.ipc.send("peard:setup-seeked-listener"), e.ipc.send("peard:setup-time-changed-listener"), e.ipc.send("peard:setup-repeat-changed-listener"), e.ipc.send("peard:setup-like-changed-listener"), e.ipc.send("peard:setup-volume-changed-listener"), e.ipc.send("peard:setup-shuffle-changed-listener");
		}), e.ipc.on("peard:repeat-changed", (e) => this.currentRepeatMode = e), e.ipc.on("peard:volume-changed", (e) => this.volumeState = e), this.run(t);
	},
	stop() {
		this.end();
	},
	onConfigChange(e) {
		let t = this.oldConfig;
		if (t?.hostname === e.hostname && t?.port === e.port && t?.useHttps === e.useHttps && t?.certPath === e.certPath && t?.keyPath === e.keyPath) {
			this.oldConfig = e;
			return;
		}
		this.end(), this.run(e), this.oldConfig = e;
	},
	init(e) {
		this.app = new io(), this.app.use("*", ce()), this.app.use("*", async (e, t) => {
			e.header("Access-Control-Allow-Private-Network", "true"), await t();
		}), this.app.use("/api/*", async (t, n) => {
			if (t.req.path.endsWith("v1/ws")) return await n();
			let r = await e.getConfig();
			return r.authStrategy === Q.NONE ? await n() : await Yo({
				secret: r.secret,
				alg: "HS256"
			})(t, n);
		}), this.app.use("/api/*", async (t, n) => {
			if (t.req.path.endsWith("v1/ws")) return await n();
			let r = await $o.spa(await t.get("jwtPayload")), i = await e.getConfig();
			return i.authStrategy === Q.NONE || r.success && i.authorizedClients.includes(r.data.id) ? await n() : (t.status(401), t.body("Unauthorized"));
		}), fs(this.app, e, () => this.songInfo, () => this.currentRepeatMode, () => e.window.webContents.executeJavaScript("document.querySelector(\"#like-button-renderer\")?.likeStatus"), () => this.volumeState), hs(this.app, e), gs(this.app, e, te), this.app.openAPIRegistry.registerComponent("securitySchemes", "bearerAuth", {
			type: "http",
			scheme: "bearer",
			bearerFormat: "JWT"
		}), this.app.doc("/doc", {
			openapi: "3.1.0",
			info: {
				version: "1.0.0",
				title: `${r} API Server`,
				description: "Note: You need to get an access token using the `/auth/{id}` endpoint first to call any API endpoints under `/api`."
			},
			security: [{ bearerAuth: [] }]
		}), this.app.get("/swagger", Ri({ url: "/doc" }));
	},
	run(e) {
		if (this.app) try {
			let t = new f.default({ noServer: !0 }), n = e.useHttps && e.certPath && e.keyPath ? {
				fetch: this.app.fetch.bind(this.app),
				port: e.port,
				hostname: e.hostname,
				createServer: ji,
				serverOptions: {
					key: Di(e.keyPath),
					cert: Di(e.certPath)
				},
				websocket: { server: t }
			} : {
				fetch: this.app.fetch.bind(this.app),
				port: e.port,
				hostname: e.hostname,
				createServer: Ai,
				websocket: { server: t }
			};
			this.server = ee(n);
		} catch (e) {
			console.error(e);
		}
	},
	end() {
		this.server?.close(), this.server = void 0;
	}
}), vs = async ({ getConfig: e, setConfig: n, window: r }) => {
	let i = await e();
	return [
		{
			label: t("plugins.api-server.menu.hostname.label"),
			type: "normal",
			async click() {
				let i = await e(), a = await ki({
					title: t("plugins.api-server.prompt.hostname.title"),
					label: t("plugins.api-server.prompt.hostname.label"),
					value: i.hostname,
					type: "input",
					width: 380,
					...o()
				}, r) ?? i.hostname ?? $.hostname;
				n({
					...i,
					hostname: a
				});
			}
		},
		{
			label: t("plugins.api-server.menu.port.label"),
			type: "normal",
			async click() {
				let i = await e(), a = await ki({
					title: t("plugins.api-server.prompt.port.title"),
					label: t("plugins.api-server.prompt.port.label"),
					value: i.port,
					type: "counter",
					counterOptions: {
						minimum: 0,
						maximum: 65565
					},
					width: 380,
					...o()
				}, r) ?? i.port ?? $.port;
				n({
					...i,
					port: a
				});
			}
		},
		{
			label: t("plugins.api-server.menu.auth-strategy.label"),
			type: "submenu",
			submenu: [{
				label: t("plugins.api-server.menu.auth-strategy.submenu.auth-at-first.label"),
				type: "radio",
				checked: i.authStrategy === Q.AUTH_AT_FIRST,
				click() {
					n({
						...i,
						authStrategy: Q.AUTH_AT_FIRST
					});
				}
			}, {
				label: t("plugins.api-server.menu.auth-strategy.submenu.none.label"),
				type: "radio",
				checked: i.authStrategy === Q.NONE,
				click() {
					n({
						...i,
						authStrategy: Q.NONE
					});
				}
			}]
		},
		{
			label: t("plugins.api-server.menu.https.label"),
			type: "submenu",
			submenu: [
				{
					label: t("plugins.api-server.menu.https.submenu.enable-https.label"),
					type: "checkbox",
					checked: i.useHttps,
					click(e) {
						n({
							...i,
							useHttps: e.checked
						});
					}
				},
				{
					label: t("plugins.api-server.menu.https.submenu.cert.label"),
					type: "normal",
					async click() {
						let i = await e(), a = await S.showOpenDialog(r, {
							title: t("plugins.api-server.menu.https.submenu.cert.dialogTitle"),
							filters: [{
								name: "Certificate",
								extensions: ["crt", "pem"]
							}],
							properties: ["openFile"]
						});
						!a.canceled && a.filePaths.length > 0 && n({
							...i,
							certPath: a.filePaths[0]
						});
					}
				},
				{
					label: t("plugins.api-server.menu.https.submenu.key.label"),
					type: "normal",
					async click() {
						let i = await e(), a = await S.showOpenDialog(r, {
							title: t("plugins.api-server.menu.https.submenu.key.dialogTitle"),
							filters: [{
								name: "Private Key",
								extensions: ["key", "pem"]
							}],
							properties: ["openFile"]
						});
						!a.canceled && a.filePaths.length > 0 && n({
							...i,
							keyPath: a.filePaths[0]
						});
					}
				}
			]
		}
	];
}, ys = i({
	name: () => t("plugins.api-server.name"),
	description: () => t("plugins.api-server.description"),
	restartNeeded: !1,
	config: $,
	addedVersion: "3.6.X",
	menu: vs,
	backend: _s
}), bs = {
	name: () => t("plugins.api-server.name"),
	description: () => t("plugins.api-server.description"),
	restartNeeded: !1,
	config: $,
	addedVersion: "3.6.X",
	menu: vs
};
//#endregion
export { ys as default, bs as pluginStub };
