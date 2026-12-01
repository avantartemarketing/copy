# Tweet rewrite eval

18 tweets over X's limit, 3 samples each.

| run | drafts | in band | over ceiling | over 280 | checklist missed | shown | mean length | cost |
|---|---|---|---|---|---|---|---|---|
| claude-fable-5-2 (high) | 54 | 31 | 0 | 0 | 0 | 30 | 215 | $7.22 |
| claude-opus-5-5 (medium) | 54 | 44 | 4 | 0 | 5 | 47 | 222 | $2.6 |
| claude-fable-5-1 (high) · V1 prompt | 54 | 0 | 50 | 2 | 4 | 50 | 270 | $5.53 |

## Every draft

| run | brief | whose | sample | length | band | ceiling | attempts | missed |
|---|---|---|---|---|---|---|---|---|
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | brand | 0 | 214 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | brand | 1 | 214 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | brand | 2 | 216 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | brand | 0 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | brand | 1 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | brand | 2 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | brand | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | brand | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | brand | 2 | 220 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | artist | 0 | 209 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | artist | 1 | 215 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | artist | 2 | 208 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | brand | 0 | 202 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | brand | 1 | 217 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | brand | 2 | 209 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | artist | 0 | 204 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | artist | 1 | 215 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | artist | 2 | 215 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | brand | 0 | 212 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | brand | 1 | 208 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | brand | 2 | 213 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | artist | 0 | 217 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | artist | 1 | 218 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | artist | 2 | 217 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | brand | 0 | 215 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | brand | 1 | 207 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | brand | 2 | 218 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | artist | 1 | 220 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | artist | 2 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | brand | 0 | 215 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | brand | 1 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | brand | 2 | 215 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | robert-longo-le-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | brand | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | brand | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | brand | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | brand | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | brand | 1 | 239 | 206–240 | 240 | 1 |  |
| claude-fable-5-2 (high) | salvador-dali-le-26 | brand | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | artist | 0 | 214 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | artist | 1 | 217 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | artist | 2 | 209 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | brand | 0 | 209 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | brand | 1 | 219 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | brand | 2 | 215 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | artist | 0 | 219 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | artist | 1 | 221 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | artist | 2 | 220 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | brand | 0 | 219 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | brand | 1 | 219 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | brand | 2 | 220 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | artist | 0 | 218 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | artist | 1 | 217 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | artist | 2 | 220 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | brand | 0 | 220 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | brand | 1 | 211 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | brand | 2 | 214 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | artist | 0 | 215 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | artist | 1 | 230 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | artist | 2 | 237 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | brand | 0 | 231 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | brand | 1 | 225 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | brand | 2 | 202 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | artist | 0 | 204 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | artist | 1 | 204 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | artist | 2 | 204 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | brand | 0 | 203 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | brand | 1 | 212 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | brand | 2 | 215 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | artist | 0 | 215 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | artist | 1 | 218 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | artist | 2 | 215 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | brand | 0 | 214 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | brand | 1 | 218 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | brand | 2 | 218 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | artist | 0 | 219 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | artist | 1 | 219 | 180–220 | 240 | 2 |  |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | artist | 2 | 220 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | brand | 0 | 215 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | brand | 1 | 210 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | brand | 2 | 215 | 180–220 | 240 | 1 |  |
| claude-opus-5-5 (medium) | robert-longo-le-26 | artist | 0 | 250 | 214–240 | 240 | 2 | Says limited edition |
| claude-opus-5-5 (medium) | robert-longo-le-26 | artist | 1 | 238 | 214–240 | 240 | 2 | Says limited edition |
| claude-opus-5-5 (medium) | robert-longo-le-26 | artist | 2 | 243 | 214–240 | 240 | 2 | Says limited edition |
| claude-opus-5-5 (medium) | robert-longo-le-26 | brand | 0 | 262 | 214–240 | 240 | 2 | Says limited edition |
| claude-opus-5-5 (medium) | robert-longo-le-26 | brand | 1 | 254 | 214–240 | 240 | 2 | Says limited edition |
| claude-opus-5-5 (medium) | robert-longo-le-26 | brand | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | artist | 0 | 240 | 205–240 | 240 | 2 |  |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | artist | 1 | 237 | 205–240 | 240 | 1 |  |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | artist | 2 | 230 | 205–240 | 240 | 1 |  |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | brand | 0 | 237 | 206–240 | 240 | 1 |  |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | brand | 1 | 240 | 206–240 | 240 | 1 |  |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | brand | 2 | 235 | 206–240 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | artist | 0 | 275 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | artist | 1 | 271 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | artist | 2 | 276 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | brand | 0 | 266 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | brand | 1 | 269 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | brand | 2 | 278 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | artist | 0 | 275 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | artist | 1 | 275 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | artist | 2 | 278 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | brand | 0 | 277 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | brand | 1 | 275 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | brand | 2 | 268 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | artist | 0 | 277 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | artist | 1 | 273 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | artist | 2 | 270 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | brand | 0 | 273 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | brand | 1 | 273 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | brand | 2 | 273 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | artist | 0 | 272 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | artist | 1 | 268 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | artist | 2 | 274 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | brand | 0 | 257 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | brand | 1 | 258 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | brand | 2 | 258 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | artist | 0 | 272 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | artist | 1 | 244 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | artist | 2 | 248 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | brand | 0 | 259 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | brand | 1 | 259 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | brand | 2 | 263 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | artist | 0 | 274 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | artist | 1 | 274 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | artist | 2 | 274 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | brand | 0 | 270 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | brand | 1 | 270 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | brand | 2 | 278 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | artist | 0 | 278 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | artist | 1 | 271 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | artist | 2 | 273 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | brand | 0 | 264 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | brand | 1 | 256 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | brand | 2 | 249 | 180–220 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | artist | 2 | 291 | 214–240 | 240 | 1 | Says limited edition; 291 of 280 characters |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | brand | 0 | 286 | 214–240 | 240 | 1 | Says limited edition; 286 of 280 characters |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | brand | 1 | 278 | 214–240 | 240 | 1 | Says limited edition |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | brand | 2 | 273 | 214–240 | 240 | 1 | Says limited edition |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | artist | 0 | 278 | 205–240 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | brand | 0 | 271 | 206–240 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | brand | 1 | 275 | 206–240 | 240 | 1 |  |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | brand | 2 | 274 | 206–240 | 240 | 1 |  |
