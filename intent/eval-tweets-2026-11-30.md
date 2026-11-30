# Tweet rewrite eval

18 tweets over X's limit, 3 samples each.

| run | drafts | in band | over ceiling | over 280 | checklist missed | shown | mean length | cost |
|---|---|---|---|---|---|---|---|---|
| claude-fable-5-2 (high) | 54 | 7 | 0 | 0 | 0 | 7 | 218 | $1.97 |
| claude-opus-5-5 (medium) | 54 | 0 | 0 | 0 | 0 | 0 | 0 | $0.0 |
| claude-fable-5-1 (high) · V1 prompt | 54 | 0 | 0 | 0 | 0 | 0 | 0 | $0.0 |

## Every draft

| run | brief | whose | sample | length | band | ceiling | attempts | missed |
|---|---|---|---|---|---|---|---|---|
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | artist | 1 | 217 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | artist | 2 | 217 | 180–220 | 240 | 2 |  |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | brand | 0 | 217 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | brand | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | aiweiwei-embroidery-tl-26 | brand | 2 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | artist | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | artist | 1 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | artist | 2 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | brand | 0 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | brand | 1 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | glenn-ligon-le-26 | brand | 2 | 219 | 180–220 | 240 | 1 |  |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | brand | 0 | error: Claude's answer was cut off before the end. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | grayson-perry-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | gregory-crewdson-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | joel-mesler-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | lucian-freud-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | maurizio-cattelan-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | robert-longo-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-2 (high) | salvador-dali-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | aiweiwei-embroidery-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | glenn-ligon-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | grayson-perry-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | gregory-crewdson-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | joel-mesler-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | lucian-freud-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | maurizio-cattelan-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | robert-longo-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | robert-longo-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | robert-longo-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | robert-longo-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | robert-longo-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | robert-longo-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-opus-5-5 (medium) | salvador-dali-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | aiweiwei-embroidery-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | glenn-ligon-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | grayson-perry-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | gregory-crewdson-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | joel-mesler-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | lucian-freud-tl-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | maurizio-cattelan-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | robert-longo-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | artist | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | artist | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | artist | 2 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | brand | 0 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | brand | 1 | error: Claude answered 400; try again in a moment. | | | | |
| claude-fable-5-1 (high) · V1 prompt | salvador-dali-le-26 | brand | 2 | error: Claude answered 400; try again in a moment. | | | | |
